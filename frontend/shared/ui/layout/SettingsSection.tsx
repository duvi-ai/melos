import { Plus } from 'lucide-react';
import type { ComponentProps, FormEventHandler, ReactNode } from 'react';

import styles from './SettingsSection.module.css';

export function SettingsLayout({
  children,
  busy,
}: {
  children: ReactNode;
  busy?: boolean;
}) {
  return (
    <div className={styles.layout} aria-busy={busy || undefined}>
      {children}
    </div>
  );
}

export function SettingsStack({ children }: { children: ReactNode }) {
  return <div className={styles.stack}>{children}</div>;
}

export function SettingsGroup({
  heading,
  description,
  badge,
  action,
  children,
}: {
  heading?: string;
  description?: ReactNode;
  badge?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className={styles.group}>
      {heading && (
        <div className={styles.groupHead}>
          <div className={styles.groupMain}>
            <span className={styles.groupLine}>
              <h2 className={styles.groupTitle}>{heading}</h2>
              {badge}
            </span>
            {description && <p className={styles.groupMeta}>{description}</p>}
          </div>
          {action && <span className={styles.groupAction}>{action}</span>}
        </div>
      )}
      {children}
    </section>
  );
}

export function SettingsCard({
  children,
  padded,
  scroll,
  className,
}: {
  children: ReactNode;
  padded?: boolean;
  scroll?: boolean;
  className?: string;
}) {
  return (
    <div
      className={className ? `${styles.card} ${className}` : styles.card}
      data-padded={padded || undefined}
      data-scroll={scroll || undefined}
    >
      {children}
    </div>
  );
}

export function SettingRow({
  mark,
  label,
  description,
  children,
  align = 'center',
  full,
}: {
  mark?: ReactNode;
  label?: ReactNode;
  description?: ReactNode;
  children?: ReactNode;
  align?: 'center' | 'start';
  full?: boolean;
}) {
  return (
    <div
      className={styles.row}
      data-align={align}
      data-full={full || undefined}
    >
      {mark}
      {(label || description) && (
        <div className={styles.rowMain}>
          {label && <span className={styles.rowLabel}>{label}</span>}
          {description && <span className={styles.rowMeta}>{description}</span>}
        </div>
      )}
      {children && <div className={styles.rowEnd}>{children}</div>}
    </div>
  );
}

export function SettingsFields({ children }: { children: ReactNode }) {
  return <div className={styles.fields}>{children}</div>;
}

export function SettingAdd({
  children,
  ...props
}: Omit<ComponentProps<'button'>, 'className' | 'type'>) {
  return (
    <button {...props} className={styles.add} type="button">
      <Plus aria-hidden="true" />
      {children}
    </button>
  );
}

export function SettingItem({
  children,
  ...props
}: Omit<ComponentProps<'button'>, 'className' | 'type'>) {
  return (
    <button {...props} className={styles.item} type="button">
      <span className={styles.itemText}>{children}</span>
    </button>
  );
}

export function SettingsForm({
  onSubmit,
  children,
}: {
  onSubmit: FormEventHandler<HTMLFormElement>;
  children: ReactNode;
}) {
  return (
    <form className={styles.form} onSubmit={onSubmit}>
      {children}
    </form>
  );
}

export function SettingsFoot({
  hint,
  children,
}: {
  hint?: string;
  children: ReactNode;
}) {
  return (
    <div className={styles.foot}>
      <span className={styles.footHint} role="status" aria-live="polite">
        {hint}
      </span>
      <span className={styles.footEnd}>{children}</span>
    </div>
  );
}

export function SettingsControl({ children }: { children: ReactNode }) {
  return <span className={styles.control}>{children}</span>;
}
