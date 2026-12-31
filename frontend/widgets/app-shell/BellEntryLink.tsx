import Link from 'next/link';

import type { BellEntry } from '@/entities/bell';
import { postHref, topicOf } from '@/entities/post';
import { withSearchParams } from '@/shared/lib/search-param';
import { MelosFace } from '@/shared/ui/brand/MelosFace';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import styles from './Bell.module.css';

export function BellEntryLink({
  entry,
  isNew,
  onOpen,
}: {
  entry: BellEntry;
  isNew: boolean;
  onOpen: () => void;
}) {
  const { author, post } = entry;
  const did = entry.is_question
    ? 'has a question'
    : entry.is_reply
      ? 'replied'
      : 'commented';

  return (
    <Link
      className={styles.entry}
      href={withSearchParams(postHref(post.id, post.is_own), {
        tab: entry.thread_id && 'comments',
        comment: entry.thread_id,
      })}
      prefetch={false}
      scroll={false}
      data-new={isNew || undefined}
      onClick={onOpen}
    >
      {author ? <Avatar id={author.id} name={author.name} /> : <MelosFace />}
      <span className={styles.body}>
        <span className={styles.top}>
          <span className={styles.who}>
            <strong>{author?.name ?? 'Melos'}</strong> {did}
          </span>
          <span className={styles.when}>
            <DateTime value={entry.created_at} recent />
          </span>
        </span>
        <span className={styles.text}>{entry.text}</span>
        <span className={styles.topic}>{topicOf(post)}</span>
      </span>
      {isNew && <span className={styles.dot} role="img" aria-label="New" />}
    </Link>
  );
}
