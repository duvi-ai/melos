import type { ReactNode } from 'react';

import styles from './Panel.module.css';

export function Panel({
  title,
  unit,
  link,
  children,
}: {
  title: string;
  unit?: ReactNode;
  link?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className={styles.panel}>
      <header className={styles.head}>
        <h2 className={styles.title}>{title}</h2>
        {unit && <span className={styles.unit}>{unit}</span>}
      </header>
      {children}
      {link && <div className={styles.link}>{link}</div>}
    </section>
  );
}

export function PanelGrid({ children }: { children: ReactNode }) {
  return <div className={styles.grid}>{children}</div>;
}

export function PanelPage({
  children,
  busy,
}: {
  children: ReactNode;
  busy?: boolean;
}) {
  return (
    <div className={styles.page} aria-busy={busy || undefined}>
      {children}
    </div>
  );
}

export function PanelNote({ children }: { children: ReactNode }) {
  return <p className={styles.note}>{children}</p>;
}

export function PanelSection({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className={styles.section}>
      <h2 className={styles.title}>{title}</h2>
      {children}
    </section>
  );
}

export function PanelEmpty({ children }: { children: ReactNode }) {
  return <div className={styles.empty}>{children}</div>;
}
