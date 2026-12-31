'use client';

import type { RefObject } from 'react';
import styles from './DayPicker.module.css';

export function DayPicker({
  ref,
  value,
  min,
  onPick,
}: {
  ref: RefObject<HTMLInputElement | null>;
  value: string | null;
  min: string;
  onPick: (day: string) => void;
}) {
  return (
    <input
      ref={ref}
      className={styles.picker}
      type="date"
      tabIndex={-1}
      aria-hidden="true"
      min={min}
      value={value ?? ''}
      onChange={({ target }) => {
        if (target.value >= min && target.value !== value) onPick(target.value);
      }}
    />
  );
}
