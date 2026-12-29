import Image from 'next/image';
import type { ReactNode } from 'react';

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
            <Image
              src="/icon.svg"
              alt=""
              width={48}
              height={48}
              loading="eager"
            />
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
