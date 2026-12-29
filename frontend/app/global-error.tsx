'use client';

import { ThemeSync } from '@/shared/ui/theme/ThemeSync';
import './tokens/index.css';
import './globals.css';
import styles from './global-error.module.css';

export default function GlobalError({ retry }: { retry: () => void }) {
  return (
    <html lang="en" className={styles.root}>
      <body className={styles.body}>
        <ThemeSync />
        <title>Unable to load Melos</title>
        <main className={styles.panel}>
          <span className={styles.code}>Error</span>
          <h1 className={styles.title}>Unable to load Melos</h1>
          <p className={styles.lede}>Try again, or come back in a moment.</p>
          <button className={styles.retry} type="button" onClick={retry}>
            Try again
          </button>
        </main>
      </body>
    </html>
  );
}
