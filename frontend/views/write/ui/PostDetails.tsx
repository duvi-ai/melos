'use client';

import { Activity } from 'lucide-react';
import { useRef } from 'react';

import type { Post } from '@/entities/post';
import { longDayLabel } from '@/shared/lib/date-range';
import { useRequest } from '@/shared/lib/use-request';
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
  const input = useRef<HTMLInputElement>(null);
  const { pending, error, run } = useRequest();
  const label = post.day ? longDayLabel(post.day) : 'No day';

  function move(day: string) {
    if (!onMove || day < today || day === post.day) return;
    void run(() => onMove(day), 'Unable to move this post. Try again.');
  }

  return (
    <div className={styles.body}>
      <div className={styles.property}>
        <span className={styles.label}>Day</span>
        {onMove && post.state !== 'posted' ? (
          <>
            <button
              type="button"
              className={styles.day}
              disabled={pending}
              aria-label={`Day: ${label}. Change`}
              onClick={() => input.current?.showPicker()}
            >
              {label}
            </button>
            <input
              ref={input}
              className={styles.picker}
              type="date"
              tabIndex={-1}
              aria-hidden="true"
              min={today}
              value={post.day ?? ''}
              onChange={(event) => move(event.target.value)}
            />
          </>
        ) : (
          <span>{label}</span>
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
