'use client';

import { Check, RotateCcw, SmilePlus, Undo2 } from 'lucide-react';
import { useId, useRef, useState } from 'react';

import {
  commentPath,
  REQUEST_MARKS,
  type Comment,
  type ReactionKind,
  type Thread,
} from '@/entities/comment';
import { undoPath } from '@/entities/message';
import { apiFetch } from '@/shared/api/browser';
import { counted } from '@/shared/lib/format';
import { useRequest } from '@/shared/lib/use-request';
import { IconButton } from '@/shared/ui/action/IconButton';
import { RowMenu, type RowMenuItem } from '@/shared/ui/action/RowMenu';
import { MelosFace } from '@/shared/ui/brand/MelosFace';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import { isEarly, withReaction } from '../model/show-early';
import type { Comments } from '../model/use-comments';
import { CommentField } from './CommentField';
import { ReactionPicker, ReactionPill } from './Reactions';
import styles from './comments.module.css';

export function CommentText({
  comment,
  thread,
  personId,
  canSettle,
  quote,
  lost,
  comments,
  onOpen,
}: {
  comment: Comment;
  thread: Thread;
  personId: string;
  canSettle: boolean;
  quote: string | null;
  lost: boolean;
  comments: Comments;
  onOpen: () => void;
}) {
  const pickerId = useId();
  const trigger = useRef<HTMLElement>(null);
  const [changing, setChanging] = useState(false);
  const { pending, error, run } = useRequest();
  const path = commentPath(comments.organizationId, comment.id);
  const byMelos = comment.made_by === 'melos';
  const mark = comment.request_state && REQUEST_MARKS[comment.request_state];
  const isFirst = comment.id === thread.id;
  const settles = isFirst && canSettle;
  const done = thread.done_at !== null;

  async function send(
    call: () => Promise<Thread>,
    failure: string,
  ): Promise<boolean> {
    const result = await run(call, failure);
    if (result.ok) comments.receive(result.value);
    return result.ok;
  }

  function react(kind: ReactionKind, reacted: boolean) {
    void comments.showEarly(
      withReaction(comment.id, kind, comments.me, reacted),
      () =>
        send(
          () =>
            apiFetch(`${path}/reactions/${kind}`, {
              method: reacted ? 'DELETE' : 'PUT',
            }),
          'Unable to react. Try again.',
        ),
    );
  }

  async function settle() {
    const sent = await send(
      () => apiFetch(`${path}/${done ? 'reopen' : 'done'}`, { method: 'POST' }),
      'Unable to change this comment. Try again.',
    );
    if (sent) comments.select(null);
  }

  async function change(text: string) {
    const sent = await send(
      () => apiFetch(path, { method: 'PATCH', body: JSON.stringify({ text }) }),
      'Unable to save. Try again.',
    );
    if (sent) setChanging(false);
    return sent;
  }

  async function remove() {
    await apiFetch(path, { method: 'DELETE' });
    comments.forget(comment.id);
  }

  async function undo({ action_id }: { action_id: string }) {
    const result = await run(
      () =>
        apiFetch(undoPath(comments.organizationId, action_id), {
          method: 'POST',
        }),
      'Unable to undo. Try again.',
    );
    if (result.ok) comments.refresh();
  }

  const replies = isFirst ? thread.replies.length : 0;
  const menu: RowMenuItem[] = [
    ...(byMelos
      ? []
      : [{ label: 'Change', onSelect: () => setChanging(true) }]),
    replies > 0
      ? {
          label: 'Delete',
          title: 'Delete this comment?',
          description: `${counted(replies, 'reply goes', 'replies go')} with it. This can’t be undone.`,
          confirmLabel: 'Delete',
          failure: 'Unable to delete this comment. Try again.',
          action: remove,
        }
      : {
          label: 'Delete',
          danger: true,
          onSelect: () =>
            void run(remove, 'Unable to delete this comment. Try again.'),
        },
  ];

  return (
    <div className={styles.said}>
      {byMelos ? (
        <MelosFace />
      ) : (
        <Avatar
          id={comment.author.id}
          name={comment.author.name}
          size="small"
        />
      )}
      <p className={styles.meta}>
        <button
          type="button"
          className={styles.author}
          aria-expanded={
            isFirst ? comments.selectedId === thread.id : undefined
          }
          onClick={onOpen}
        >
          {byMelos ? 'Melos' : comment.author.name}
        </button>
        <small>
          <DateTime value={comment.created_at} recent />
          {comment.edited_at && ', edited'}
        </small>
      </p>
      {!changing && !isEarly(comment) && (
        <div className={styles.tools}>
          <IconButton
            label="React"
            popoverTarget={pickerId}
            onClick={(event) => {
              trigger.current = event.currentTarget;
            }}
          >
            <SmilePlus aria-hidden="true" />
          </IconButton>
          {settles && (
            <IconButton
              label={done ? 'Open again' : 'Done'}
              disabled={pending}
              onClick={() => void settle()}
            >
              {done ? (
                <RotateCcw aria-hidden="true" />
              ) : (
                <Check aria-hidden="true" />
              )}
            </IconButton>
          )}
          {comment.author.id === personId && (
            <RowMenu label="More" items={menu} />
          )}
        </div>
      )}
      <ReactionPicker
        id={pickerId}
        personId={personId}
        reactions={comment.reactions}
        trigger={trigger}
        onChoose={react}
      />
      {quote && <q className={styles.quote}>{quote}</q>}
      {lost && (
        <small className={styles.lost}>These words have changed since</small>
      )}
      {changing ? (
        <CommentField
          label="Change comment"
          first={comment.text}
          saves
          pending={pending}
          onSend={change}
          onCancel={() => setChanging(false)}
        />
      ) : (
        <p className={styles.words}>{comment.text}</p>
      )}
      {mark && !mark.emoji && (
        <small className={styles.state} data-state={comment.request_state}>
          {mark.label}
        </small>
      )}
      {comment.change?.undone_at && (
        <small className={styles.state}>Undone</small>
      )}
      {comment.change && !comment.change.undone_at && (
        <button
          type="button"
          className={styles.undo}
          disabled={pending}
          onClick={() => comment.change && void undo(comment.change)}
        >
          <Undo2 aria-hidden="true" />
          Undo
        </button>
      )}
      <div className={styles.reactions}>
        {mark?.emoji && (
          <span
            className={styles.mark}
            role="img"
            aria-label={mark.label}
            data-hint={mark.label}
          >
            {mark.emoji}
          </span>
        )}
        <ReactionPill
          personId={personId}
          reactions={comment.reactions}
          pickerId={pickerId}
          onOpen={(pill) => {
            trigger.current = pill;
          }}
        />
      </div>
      {error && (
        <p className={styles.failed} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
