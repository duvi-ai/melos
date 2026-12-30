import Link, { useLinkStatus } from 'next/link';

import { POST_STATE_LABELS, type PostRow } from '@/entities/post';
import { dateLabel, zonedTime } from '@/shared/lib/calendar';
import { dateOfKey } from '@/shared/lib/date-range';
import styles from './write.module.css';

function PostDay({
  day,
  today,
  inWeek,
}: {
  day: string | null;
  today: string;
  inWeek: boolean;
}) {
  if (!day) return <span className={styles.date}>No day</span>;

  const time = zonedTime(dateOfKey(day), 'UTC');
  const [number, month] = dateLabel(time).split(' ');
  const near = day === today ? 'Today' : time.weekday;
  return (
    <time className={styles.date} dateTime={day}>
      {inWeek ? near : month}
      <span className={styles.dayNumber}>{number}</span>
    </time>
  );
}

function Pending() {
  const { pending } = useLinkStatus();
  return <span hidden data-pending={pending || undefined} />;
}

export function PostRowLink({
  post,
  author,
  today,
  inWeek,
  open,
  href,
}: {
  post: PostRow;
  author: string | null;
  today: string;
  inWeek: boolean;
  open: boolean;
  href: string;
}) {
  return (
    <Link
      className={styles.row}
      href={href}
      prefetch={false}
      scroll={false}
      aria-current={open || undefined}
      data-post={post.id}
    >
      <PostDay day={post.day} today={today} inWeek={inWeek} />
      <span className={styles.rowMain}>
        <span className={styles.rowTopic}>{post.topic || 'No topic yet'}</span>
        <span className={styles.rowState} data-state={post.state}>
          {author && `${author}, `}
          {POST_STATE_LABELS[post.state]}
        </span>
      </span>
      <Pending />
    </Link>
  );
}
