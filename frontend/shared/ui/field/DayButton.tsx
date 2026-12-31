'use client';

import { useRef } from 'react';

import { longDayLabel } from '@/shared/lib/date-range';
import styles from './DayButton.module.css';
import { DayPicker } from './DayPicker';

export const NO_DAY = 'No day';

export function DayButton({
  id,
  value,
  min,
  disabled,
  framed,
  onPick,
}: {
  id?: string;
  value: string | null;
  min: string;
  disabled?: boolean;
  framed?: boolean;
  onPick: (day: string) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const label = value ? longDayLabel(value) : NO_DAY;

  return (
    <span className={styles.wrap}>
      <button
        id={id}
        type="button"
        className={framed ? styles.framed : styles.day}
        disabled={disabled}
        aria-label={`Day: ${label}. Change`}
        onClick={() => input.current?.showPicker()}
      >
        {label}
      </button>
      <DayPicker ref={input} value={value} min={min} onPick={onPick} />
    </span>
  );
}
