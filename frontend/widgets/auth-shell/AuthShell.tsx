import type { ReactNode } from 'react';

import { SITE_NAME } from '@/shared/config/site';
import styles from './AuthShell.module.css';

export function AuthShell({
  title,
  lede,
  badge,
  children,
  alt,
}: {
  title: string;
  lede?: string;
  badge?: ReactNode;
  children?: ReactNode;
  alt?: ReactNode;
}) {
  return (
    <main className={styles.page}>
      <div className={styles.column}>
        <div className={styles.top}>
          {badge ?? (
            <span className={styles.brand} aria-hidden="true">
              {SITE_NAME.charAt(0)}
            </span>
          )}
          <h1 className={styles.title}>{title}</h1>
          {lede && <p className={styles.lede}>{lede}</p>}
        </div>

        {children}

        {alt && <p className={styles.alt}>{alt}</p>}
      </div>
    </main>
  );
}
