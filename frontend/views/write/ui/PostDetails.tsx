'use client';

import { Activity } from 'lucide-react';

import type { Post } from '@/entities/post';
import { longDayLabel } from '@/shared/lib/date-range';
import { useRequest } from '@/shared/lib/use-request';
import { DayButton, NO_DAY } from '@/shared/ui/field/DayButton';
import styles from './side.module.css';

export function PostDetails({
  post,
  today,
  onMove,
}: {
  post: Post;
  today: string;
  onMove: ((day: string) => Promise<void>) | null;
}) {
  const { pending, error, run } = useRequest();

  function move(day: string) {
    if (onMove)
      void run(() => onMove(day), 'Unable to move this post. Try again.');
  }

  return (
    <div className={styles.body}>
      <div className={styles.property}>
        <span className={styles.label}>Day</span>
        {onMove && post.state !== 'posted' ? (
          <DayButton
            value={post.day}
            min={today}
            disabled={pending}
            onPick={move}
          />
        ) : (
          <span>{post.day ? longDayLabel(post.day) : NO_DAY}</span>
        )}
        {post.day_reason && <p className={styles.reason}>{post.day_reason}</p>}
      </div>
      {error && (
        <p className={styles.failed} role="alert">
          {error}
        </p>
      )}
      {post.updates.length > 0 && (
        <section className={styles.sources}>
          <h2 className={styles.label}>Written from</h2>
          <ul>
            {post.updates.map(({ id, headline }) => (
              <li key={id}>
                <Activity aria-hidden="true" />
                {headline}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
