import Link from 'next/link';
import type { ReactNode } from 'react';

import styles from './IconButton.module.css';

export function IconLink({
  href,
  label,
  children,
}: {
  href: string;
  label: string;
  children: ReactNode;
}) {
  return (
    <Link
      className={styles.button}
      href={href}
      aria-label={label}
      data-hint={label}
    >
      {children}
    </Link>
  );
}
