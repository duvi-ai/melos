import Link from 'next/link';
import type { ReactNode } from 'react';

import styles from './thread.module.css';

export function ActionCard({
  title,
  href,
  lines,
  children,
}: {
  title: string;
  href: string;
  lines?: boolean;
  children: ReactNode;
}) {
  return (
    <Link className={styles.action} data-lines={lines} href={href}>
      <strong>{title}</strong>
      {children}
    </Link>
  );
}
