import { POST_STATE_LABELS, topicOf, type PostRow } from '@/entities/post';
import { dayLabel, zonedTime } from '@/shared/lib/calendar';
import { dateOfKey } from '@/shared/lib/date-range';
import { InPageLink } from '@/shared/ui/action/InPageLink';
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
  if (!day) return <span className={styles.rowDay}>No day</span>;

  const time = zonedTime(dateOfKey(day), 'UTC');
  return (
    <time className={styles.rowDay} dateTime={day}>
      {inWeek && day !== today
        ? `${time.weekday} ${time.day}`
        : dayLabel(time, zonedTime(dateOfKey(today), 'UTC'))}
    </time>
  );
}

export function PostRowLink({
  post,
  author,
  today,
  inWeek,
  open,
  href,
  onIntent,
}: {
  post: PostRow;
  author: string | null;
  today: string;
  inWeek: boolean;
  open: boolean;
  href: string;
  onIntent: () => void;
}) {
  return (
    <InPageLink
      className={styles.row}
      href={href}
      onPointerEnter={onIntent}
      onFocus={onIntent}
      aria-current={open || undefined}
      data-post={post.id}
    >
      <span className={styles.rowTop}>
        <span className={styles.rowTopic}>{topicOf(post)}</span>
        <PostDay day={post.day} today={today} inWeek={inWeek} />
      </span>
      <span
        className={styles.rowState}
        data-state={post.is_writing ? 'writing' : post.state}
      >
        {author && `${author}, `}
        {post.is_writing ? 'Being written' : POST_STATE_LABELS[post.state]}
      </span>
    </InPageLink>
  );
}
