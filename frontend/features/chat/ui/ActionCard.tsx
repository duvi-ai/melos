import Link from 'next/link';
import type { ReactNode } from 'react';

import styles from './thread.module.css';

export function ActionCard({
  title,
  href,
  children,
}: {
  title: string;
  href: string;
  children: ReactNode;
}) {
  return (
    <Link className={styles.action} href={href}>
      <strong>{title}</strong>
      {children}
    </Link>
  );
}
