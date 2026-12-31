import type { ReactNode } from 'react';

import styles from './write.module.css';

export function PostFrame({
  head,
  children,
}: {
  head?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className={styles.main}>
      <div className={styles.head}>
        <div className={styles.top}>{head}</div>
      </div>
      <div className={styles.scroll}>
        <div className={styles.post}>{children}</div>
      </div>
    </div>
  );
}
