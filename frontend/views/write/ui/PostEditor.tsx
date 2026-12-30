'use client';

import { Check, Copy, Redo2, Undo2 } from 'lucide-react';
import { useRef, useState } from 'react';

import { MOST_POST_CHARACTERS, postPath, type Post } from '@/entities/post';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { Button } from '@/shared/ui/action/Button';
import { IconButton } from '@/shared/ui/action/IconButton';
import { RowMenu, type RowMenuItem } from '@/shared/ui/action/RowMenu';
import {
  addStep,
  canRedo,
  canUndo,
  firstStep,
  redo,
  undo,
  type Steps,
} from '../model/steps';
import { usePost } from '../model/use-post';
import { PostCard } from './PostCard';
import { PostClash } from './PostClash';
import { PostText, type PostTextHandle } from './PostText';
import styles from './write.module.css';

const COUNT_FROM = 300;

export function PostEditor({
  organizationId,
  first,
  started,
  onChanged,
  onDeleted,
}: {
  organizationId: string;
  first: Post;
  started: boolean;
  onChanged: (post: Post) => void;
  onDeleted: () => void;
}) {
  const path = postPath(organizationId, first.id);
  const {
    post,
    seen,
    topic,
    text,
    editing,
    other,
    unsaved,
    changedElsewhere,
    error,
    ...actions
  } = usePost(organizationId, first, started, onChanged);
  const [steps, setSteps] = useState(() => firstStep(text));
  const [copied, setCopied] = useState(false);
  const request = useRequest();
  const field = useRef<PostTextHandle>(null);
  const left = MOST_POST_CHARACTERS - text.length;

  function type(next: string, composing: boolean) {
    actions.setText(next);
    if (composing) actions.wait();
    else actions.saveSoon(() => setSteps((current) => addStep(current, next)));
  }

  function step(next: Steps) {
    setSteps(next);
    field.current?.show(next.texts[next.at]);
  }

  function toggleEditing() {
    if (editing) {
      actions.finish();
      return;
    }
    request.clear();
    setCopied(false);
    setSteps(firstStep(text));
    actions.edit();
  }

  function mark(action: 'copied' | 'posted' | 'not-posted') {
    void actions.saveNow();
    return actions.inOrder(() =>
      apiFetch<Post>(`${path}/${action}`, { method: 'POST' }),
    );
  }

  async function copy() {
    const result = await request.run(
      () => navigator.clipboard.writeText(text),
      'Unable to copy. Try again.',
    );
    if (!result.ok) return;
    setCopied(true);
    await mark('copied').catch(() => null);
  }

  async function changeState(action: 'posted' | 'not-posted') {
    const result = await request.run(
      () => mark(action),
      'Unable to change this post. Try again.',
    );
    if (!result.ok) return;
    actions.receive(result.value);
    setCopied(false);
  }

  if (other)
    return (
      <PostClash
        before={seen?.text ?? ''}
        mine={text}
        other={other}
        onMine={actions.keepMine}
        onOther={actions.keepOther}
        onBoth={actions.keepBoth}
      />
    );

  const menu: RowMenuItem[] = [
    ...(post.state === 'posted'
      ? [
          {
            label: 'Mark as not posted',
            onSelect: () => void changeState('not-posted'),
          },
        ]
      : []),
    {
      label: 'Delete post',
      title: post.topic ? `Delete “${post.topic}”?` : 'Delete this post?',
      description: 'You can bring it back from Deleted.',
      confirmLabel: 'Delete post',
      failure: 'Unable to delete this post. Try again.',
      action: async () => {
        await actions.inOrder(() => apiFetch(path, { method: 'DELETE' }));
        onDeleted();
      },
    },
  ];

  function status(): string {
    if (copied) return 'Copied. Paste it into LinkedIn.';
    if (changedElsewhere) return 'This post also changed somewhere else.';
    if (unsaved) return 'Saving…';
    if (post.state === 'posted') return 'Posted';
    return seen ? 'Saved' : '';
  }

  return (
    <>
      <div className={styles.top}>
        <input
          className={styles.topic}
          aria-label="Topic"
          placeholder="What is it about?"
          maxLength={80}
          value={topic}
          autoFocus={started}
          onChange={(event) => {
            actions.setTopic(event.target.value);
            actions.saveSoon(() => {});
          }}
          onBlur={() => {
            actions.setTopic(topic.trim());
            void actions.saveNow();
          }}
        />
        <RowMenu label="More" items={menu} />
      </div>
      <PostCard post={post}>
        {editing ? (
          <PostText
            ref={field}
            value={text}
            takesFocus={!started}
            onChange={type}
            onUndo={() => canUndo(steps, text) && step(undo(steps, text))}
            onRedo={() => canRedo(steps, text) && step(redo(steps))}
          />
        ) : (
          <p className={styles.text}>
            {text || <span className={styles.quiet}>Nothing written yet.</span>}
          </p>
        )}
      </PostCard>
      <div className={styles.bar}>
        <p className={styles.status} role="status">
          {error ?? status()}
        </p>
        {error && (
          <Button size="small" onClick={() => void actions.saveNow()}>
            Retry
          </Button>
        )}
        {left < COUNT_FROM && (
          <span className={styles.count} data-over={left < 0 || undefined}>
            {left < 0 ? `${-left} too many` : `${left} left`}
          </span>
        )}
        {editing && (
          <>
            <IconButton
              label="Undo"
              disabled={!canUndo(steps, text)}
              onClick={() => step(undo(steps, text))}
            >
              <Undo2 aria-hidden="true" />
            </IconButton>
            <IconButton
              label="Redo"
              disabled={!canRedo(steps, text)}
              onClick={() => step(redo(steps))}
            >
              <Redo2 aria-hidden="true" />
            </IconButton>
          </>
        )}
        <Button
          variant={editing ? 'primary' : 'secondary'}
          onClick={toggleEditing}
        >
          {editing ? 'Done' : 'Edit text'}
        </Button>
        {!editing &&
          (copied && post.state !== 'posted' ? (
            <Button
              variant="primary"
              pending={request.pending}
              onClick={() => void changeState('posted')}
            >
              <Check aria-hidden="true" />
              I’ve posted it
            </Button>
          ) : (
            <Button
              variant="primary"
              disabled={!text.trim() || left < 0}
              onClick={() => void copy()}
            >
              <Copy aria-hidden="true" />
              Copy post
            </Button>
          ))}
      </div>
      {request.error && (
        <p className={styles.failed} role="alert">
          {request.error}
        </p>
      )}
    </>
  );
}
