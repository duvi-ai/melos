'use client';

import { useRef, useState } from 'react';

import type { Person, ThreadPage } from '@/entities/comment';
import {
  movePost,
  postPath,
  topicOf,
  type HistoryPage,
  type Post,
} from '@/entities/post';
import { useChatAbout } from '@/features/chat';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { WordChanges } from '@/shared/ui/data/WordChanges';
import { RowMenu, type RowMenuItem } from '@/shared/ui/action/RowMenu';
import type { SideTab } from '../model/side-tab';
import {
  addStep,
  canRedo,
  canUndo,
  firstStep,
  redo,
  undo,
  type Steps,
} from '../model/steps';
import { useComments } from '../model/use-comments';
import { usePickedWords } from '../model/use-picked-words';
import { usePost } from '../model/use-post';
import { EditorBar } from './EditorBar';
import { PostCard } from './PostCard';
import { PostClash } from './PostClash';
import { PostFrame } from './PostFrame';
import type { SeenSave } from './PostHistory';
import { PostLines } from './PostLines';
import { PostQuestion } from './PostQuestion';
import { PostSide } from './PostSide';
import { PostText, type PostTextHandle } from './PostText';
import { PostWords } from './PostWords';
import { SeenSaveBar } from './SeenSaveBar';
import styles from './write.module.css';

export function PostEditor({
  organizationId,
  me,
  today,
  first,
  started,
  tab,
  comments: firstComments,
  history,
  onChanged,
  onDeleted,
}: {
  organizationId: string;
  me: Person;
  today: string;
  first: Post;
  started: boolean;
  tab: SideTab;
  comments: ThreadPage;
  history: HistoryPage | null;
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
  useChatAbout(first.id, topicOf(post));
  const comments = useComments(organizationId, first.id, me, firstComments);
  const pickWords = usePickedWords(first.id, tab, comments);
  const [steps, setSteps] = useState(() => firstStep(text));
  const [copied, setCopied] = useState(false);
  const [chosen, setChosen] = useState<SeenSave | null>(null);
  const request = useRequest();
  const field = useRef<PostTextHandle>(null);
  const old = tab === 'history' && !editing ? chosen : null;
  const isWriting = post.is_writing && !editing;
  const isNeeded = post.state === 'question';
  const question =
    post.state !== 'posted' && !post.is_writing && !editing
      ? post.question
      : null;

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
    comments.select(null);
    comments.pick(null);
    setCopied(false);
    setSteps(firstStep(text));
    actions.edit();
  }

  function selectThread(threadId: string) {
    if (editing) actions.finish();
    comments.select(threadId);
  }

  function see(next: SeenSave | null) {
    if (editing) actions.finish();
    setChosen(next);
  }

  function send(action: string) {
    return () => apiFetch<Post>(`${path}/${action}`, { method: 'POST' });
  }

  async function copy() {
    const result = await request.run(
      () => navigator.clipboard.writeText(text),
      'Unable to copy. Try again.',
    );
    if (!result.ok) return;
    setCopied(true);
    void actions.saveNow();
    await actions.inOrder(send('copied')).catch(() => null);
  }

  async function changeState(action: 'posted' | 'not-posted') {
    const result = await request.run(
      () => actions.act(send(action)),
      'Unable to change this post. Try again.',
    );
    if (result.ok) setCopied(false);
  }

  async function restore(versionId: string) {
    const result = await request.run(
      () => actions.act(send(`versions/${versionId}/restore`)),
      'Unable to restore this version. Try again.',
    );
    if (result.ok) setChosen(null);
  }

  function answer(said: string) {
    void request.run(
      () =>
        actions.act(() =>
          apiFetch<Post>(`${path}/answer`, {
            method: 'POST',
            body: JSON.stringify({ text: said }),
          }),
        ),
      'Unable to send your answer. Try again.',
    );
  }

  const move = (day: string) =>
    actions.act(() => movePost(organizationId, post.id, day));

  if (other)
    return (
      <PostFrame head={<h2 className={styles.topic}>{topicOf(post)}</h2>}>
        <PostClash
          before={seen?.text ?? ''}
          mine={text}
          other={other}
          onMine={actions.keepMine}
          onOther={actions.keepOther}
          onBoth={actions.keepBoth}
        />
      </PostFrame>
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
    if (isWriting) return 'Melos is writing this';
    if (question && isNeeded) return '';
    if (post.state === 'posted') return 'Posted';
    return seen ? 'Saved' : '';
  }

  function asked() {
    if (!question || old) return null;
    return (
      <PostQuestion
        key={question}
        question={question}
        isNeeded={isNeeded}
        pending={request.pending}
        onAnswer={answer}
      />
    );
  }

  function words() {
    if (old)
      return (
        <p className={styles.text}>
          <WordChanges
            before={(old.before ?? old.save).text}
            after={old.save.text}
          />
        </p>
      );
    if (!text && isWriting) return <PostLines />;
    if (!text && question) return null;
    if (!editing)
      return (
        <PostWords
          text={text}
          mark={tab === 'comments' ? comments.markIn(text) : null}
          onPick={pickWords}
        />
      );
    return (
      <PostText
        ref={field}
        value={text}
        takesFocus={!started}
        onChange={type}
        onUndo={() => canUndo(steps, text) && step(undo(steps, text))}
        onRedo={() => canRedo(steps, text) && step(redo(steps))}
      />
    );
  }

  return (
    <>
      <PostFrame
        head={
          <>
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
          </>
        }
      >
        <PostCard post={post}>
          {isNeeded && asked()}
          {words()}
          {!isNeeded && asked()}
        </PostCard>
        {old ? (
          <SeenSaveBar
            seen={old}
            pending={request.pending}
            onRestore={
              old.save.text === text ? null : () => void restore(old.save.id)
            }
          />
        ) : (
          <EditorBar
            status={error ?? status()}
            text={text}
            editing={editing}
            pending={request.pending}
            onRetry={error ? () => void actions.saveNow() : null}
            onUndo={canUndo(steps, text) ? () => step(undo(steps, text)) : null}
            onRedo={canRedo(steps, text) ? () => step(redo(steps)) : null}
            onToggle={toggleEditing}
            onCopy={question && isNeeded ? null : () => void copy()}
            onPosted={
              copied && post.state !== 'posted'
                ? () => void changeState('posted')
                : null
            }
          />
        )}
        {request.error && (
          <p className={styles.failed} role="alert">
            {request.error}
          </p>
        )}
      </PostFrame>
      <PostSide
        organizationId={organizationId}
        personId={me.id}
        post={post}
        text={text}
        today={today}
        tab={tab}
        comments={comments}
        history={history}
        seenId={old?.save.id}
        onSelect={selectThread}
        onMove={move}
        onSee={see}
      />
    </>
  );
}
