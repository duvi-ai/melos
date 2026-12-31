'use client';

import { useEffect, useEffectEvent, useRef, useState } from 'react';

import { commentsPath, type Thread } from '@/entities/comment';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { ThreadScroll } from '@/shared/ui/layout/ThreadScroll';
import { earlyThread } from '../model/show-early';
import type { Comments } from '../model/use-comments';
import { CommentCard } from './CommentCard';
import { CommentField } from './CommentField';
import styles from './comments.module.css';

const NEW = 'new';

export function CommentList({
  personId,
  own,
  text,
  versionNumber,
  comments,
  onSelect,
}: {
  personId: string;
  own: boolean;
  text: string;
  versionNumber: number | null;
  comments: Comments;
  onSelect: (threadId: string) => void;
}) {
  const list = useRef<HTMLDivElement>(null);
  const sought = useRef<{ id: string; takesFocus: boolean } | null>(null);
  const [cardKeys] = useState(() => new Map<string, string>());
  const { pending, error, run } = useRequest();
  const { threads, picked, drafts, asked, answer, more, loadMore } = comments;
  const quote = versionNumber === null ? null : picked;
  const done = threads.filter(({ done_at }) => done_at);
  const open = threads.filter(({ done_at }) => !done_at);

  const seek = useEffectEvent(() => {
    if (asked) {
      sought.current = { id: asked, takesFocus: true };
      answer();
    }
    if (!sought.current) return;
    const { id, takesFocus } = sought.current;
    const card = list.current?.querySelector<HTMLElement>(
      `[data-thread="${id}"]`,
    );
    if (!card && more) {
      void loadMore();
      return;
    }
    sought.current = null;
    card?.scrollIntoView({ block: 'nearest' });
    if (takesFocus) card?.focus({ preventScroll: true });
  });
  useEffect(() => seek(), [threads, asked]);

  function add(content: string) {
    const thread = earlyThread(comments.me, content, quote);
    sought.current = { id: thread.id, takesFocus: false };
    return comments.showEarly(
      (threads) => [thread, ...threads],
      () => send(content, thread.id),
    );
  }

  async function send(content: string, earlyId: string) {
    const result = await run(
      () =>
        apiFetch<Thread>(
          commentsPath(comments.organizationId, comments.postId),
          {
            method: 'POST',
            body: JSON.stringify({
              text: content,
              ...(quote && {
                version_number: versionNumber,
                quote: quote.text,
                quote_start: quote.start,
              }),
            }),
          },
        ),
      'Unable to send your comment. Try again.',
    );
    if (!result.ok) return false;
    cardKeys.set(result.value.id, earlyId);
    comments.receive(result.value);
    comments.pick(null);
    return true;
  }

  const card = (thread: Thread) => (
    <CommentCard
      key={cardKeys.get(thread.id) ?? thread.id}
      thread={thread}
      personId={personId}
      own={own}
      text={text}
      comments={comments}
      onSelect={onSelect}
    />
  );

  return (
    <>
      <ThreadScroll
        className={styles.scroll}
        label="older comments"
        more={more}
        pending={comments.pending}
        error={comments.error}
        onMore={() => void loadMore()}
      >
        <div
          ref={list}
          className={styles.threads}
          role="log"
          aria-relevant="additions"
        >
          {done.length > 0 && (
            <details className={styles.done}>
              <summary>{done.length} done</summary>
              {done.map(card)}
            </details>
          )}
          {open.map(card)}
          {open.length === 0 && (
            <p className={styles.none}>
              {done.length > 0 ? 'No open comments.' : 'No comments yet.'}
            </p>
          )}
        </div>
      </ThreadScroll>
      <div className={styles.foot}>
        <CommentField
          label="Comment"
          first={drafts.get(NEW) ?? ''}
          quote={quote?.text}
          asksMelos={own}
          pending={pending}
          onType={(draft) => drafts.set(NEW, draft)}
          onSend={add}
        />
        {error && (
          <p className={styles.failed} role="alert">
            {error}
          </p>
        )}
      </div>
    </>
  );
}
