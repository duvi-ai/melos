'use client';

import { useRef } from 'react';

import { useWhenVisible } from '@/shared/lib/use-when-visible';
import { Button } from '@/shared/ui/action/Button';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import styles from './ListMore.module.css';

const PLACEHOLDERS = ['14rem', '11rem', '12.5rem'];

export function ListMore({
  more,
  pending,
  error,
  onMore,
  skeleton = true,
  inset,
}: {
  more: boolean;
  pending: boolean;
  error: string | null;
  onMore: () => void;
  skeleton?: boolean;
  inset?: boolean;
}) {
  const sentinel = useRef<HTMLDivElement>(null);
  useWhenVisible(sentinel, onMore, more && !pending && !error);

  if (!more && !error) return null;

  return (
    <div
      ref={sentinel}
      className={styles.more}
      data-inset={inset || undefined}
      aria-busy={pending || undefined}
    >
      {pending && skeleton ? (
        <div className={styles.rows}>
          {PLACEHOLDERS.map((width) => (
            <SkeletonText key={width} width={width} size="small" />
          ))}
        </div>
      ) : error && !pending ? (
        <span className={styles.failed} role="alert">
          <span className={styles.error}>{error}</span>
          <Button size="small" onClick={onMore}>
            Retry
          </Button>
        </span>
      ) : null}
    </div>
  );
}
