'use client';

import { useEffect, useLayoutEffect, useRef, type ReactNode } from 'react';

import { useSteadyScroll } from '@/shared/lib/use-steady-scroll';
import { useWhenVisible } from '@/shared/lib/use-when-visible';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { Callout } from '@/shared/ui/status/Callout';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import styles from './ThreadScroll.module.css';

export function ThreadScroll({
  className,
  label,
  more,
  pending,
  error,
  onMore,
  jump = 0,
  children,
}: {
  className?: string;
  label: string;
  more: boolean;
  pending: boolean;
  error: string | null;
  onMore: () => void;
  jump?: number;
  children: ReactNode;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const sentinel = useRef<HTMLDivElement>(null);
  useSteadyScroll(scroller);
  useWhenVisible(sentinel, onMore, more && !pending && !error, scroller);

  useEffect(() => {
    scroller.current?.setAttribute('data-ready', '');
  }, []);

  useLayoutEffect(() => {
    if (jump) scroller.current?.scrollTo({ top: 0 });
  }, [jump]);

  return (
    <div
      ref={scroller}
      className={className ? `${styles.scroll} ${className}` : styles.scroll}
    >
      {children}

      {more && !error && (
        <div
          ref={sentinel}
          className={styles.top}
          aria-busy={pending || undefined}
        >
          {pending && <SkeletonText width="12rem" size="small" />}
        </div>
      )}

      {error && (
        <div className={styles.top}>
          <Callout
            tone="danger"
            title={`Unable to load the ${label}`}
            detail={error}
          />
          <PanelButton
            variant="quiet"
            size="small"
            disabled={pending}
            onClick={onMore}
          >
            Retry
          </PanelButton>
        </div>
      )}
    </div>
  );
}
