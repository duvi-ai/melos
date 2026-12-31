'use client';

import { commentPath, type Thread } from '@/entities/comment';
import { apiFetch } from '@/shared/api/browser';
import { isPlainPress } from '@/shared/lib/plain-press';
import { useRequest } from '@/shared/lib/use-request';
import { findQuote } from '../model/quote';
import { withReply } from '../model/show-early';
import { quoteOf, type Comments } from '../model/use-comments';
import { CommentField } from './CommentField';
import { CommentText } from './CommentText';
import styles from './comments.module.css';

export function CommentCard({
  thread,
  personId,
  own,
  text,
  comments,
  onSelect,
}: {
  thread: Thread;
  personId: string;
  own: boolean;
  text: string;
  comments: Comments;
  onSelect: (threadId: string) => void;
}) {
  const { pending, error, run } = useRequest();
  const selected = comments.selectedId === thread.id;
  const quote = quoteOf(thread);
  const lost = quote !== null && findQuote(text, quote) === null;

  function open() {
    if (!selected) onSelect(thread.id);
  }

  function reply(content: string) {
    return comments.showEarly(withReply(thread.id, comments.me, content), () =>
      send(content),
    );
  }

  async function send(content: string) {
    const result = await run(
      () =>
        apiFetch<Thread>(
          `${commentPath(comments.organizationId, thread.id)}/replies`,
          { method: 'POST', body: JSON.stringify({ text: content }) },
        ),
      'Unable to send your reply. Try again.',
    );
    if (result.ok) comments.receive(result.value);
    return result.ok;
  }

  return (
    <article
      className={styles.card}
      tabIndex={-1}
      data-thread={thread.id}
      data-selected={selected || undefined}
      data-theirs={thread.author.id !== personId || undefined}
      aria-label={`Comment by ${thread.author.name}`}
      onClick={(event) => {
        if (isPlainPress(event)) open();
      }}
    >
      {[thread, ...thread.replies].map((comment) => (
        <CommentText
          key={comment.id === thread.id ? 'first' : comment.id}
          comment={comment}
          thread={thread}
          personId={personId}
          canSettle={own}
          quote={comment.id === thread.id ? thread.quote : null}
          lost={comment.id === thread.id && lost}
          comments={comments}
          onOpen={open}
        />
      ))}
      {selected && (
        <CommentField
          label="Reply"
          first={comments.drafts.get(thread.id) ?? ''}
          asksMelos={own}
          pending={pending}
          onType={(draft) => comments.drafts.set(thread.id, draft)}
          onSend={reply}
        />
      )}
      {error && (
        <p className={styles.failed} role="alert">
          {error}
        </p>
      )}
    </article>
  );
}
