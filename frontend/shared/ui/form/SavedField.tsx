import type { ReactNode } from 'react';

import { SettingRow, SettingsControl } from '../layout/SettingsSection';
import styles from './SavedField.module.css';

export function SavedField({
  id,
  label,
  description,
  stacked,
  saves,
  error,
  children,
}: {
  id: string;
  label: string;
  description?: string;
  stacked?: boolean;
  saves: number;
  error: string | null;
  children: ReactNode;
}) {
  const heading = (
    <span className={styles.heading}>
      <label htmlFor={id}>{label}</label>
      <span className={styles.status} role="status">
        {saves > 0 && !error && (
          <span key={saves} className={styles.saved}>
            Saved
          </span>
        )}
      </span>
    </span>
  );

  return (
    <div className={styles.field} data-stacked={stacked || undefined}>
      <SettingRow label={heading} description={description}>
        {!stacked && <SettingsControl>{children}</SettingsControl>}
      </SettingRow>
      {stacked && children}
      {error && (
        <p id={`${id}-error`} className={styles.error} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
