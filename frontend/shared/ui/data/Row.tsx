import Link from 'next/link';
import type { ReactNode } from 'react';

import { Badge } from '../status/Badge';
import { SkeletonText } from '../status/SkeletonText';
import { AvatarSkeleton } from './Avatar';
import styles from './Row.module.css';

export function RowList({ children }: { children: ReactNode }) {
  return <div className={styles.lines}>{children}</div>;
}

export function Row({
  href,
  onOpen,
  mark,
  name,
  detail,
  issue,
  inactive,
  mono,
  children,
}: {
  href?: string;
  onOpen?: () => void;
  mark?: ReactNode;
  name: ReactNode;
  detail?: ReactNode;
  issue?: string | null;
  inactive?: string | null;
  mono?: boolean;
  children?: ReactNode;
}) {
  const content = (
    <>
      {mark}
      <span className={styles.lineMain}>
        <span className={styles.lineTop}>
          {onOpen ? (
            <button
              className={styles.lineOpen}
              data-mono={mono || undefined}
              onClick={onOpen}
              type="button"
            >
              {name}
            </button>
          ) : (
            <span className={styles.lineName} data-mono={mono || undefined}>
              {name}
            </span>
          )}
          {issue && <Badge tone="warning">{issue}</Badge>}
          {inactive && <Badge>{inactive}</Badge>}
        </span>
        {detail && <span className={styles.lineMeta}>{detail}</span>}
      </span>
      {children && <span className={styles.lineEnd}>{children}</span>}
    </>
  );

  if (href) {
    return (
      <Link className={styles.line} href={href}>
        {content}
      </Link>
    );
  }

  return <div className={styles.line}>{content}</div>;
}

export function RowSkeleton({
  mark = true,
  children,
}: {
  mark?: boolean;
  children?: ReactNode;
}) {
  return (
    <Row
      mark={mark && <AvatarSkeleton />}
      name={<SkeletonText width="9rem" />}
      detail={<SkeletonText width="6rem" size="meta" />}
    >
      {children}
    </Row>
  );
}
