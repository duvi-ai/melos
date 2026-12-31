'use client';

import type { MouseEvent, ReactNode } from 'react';

import { isPlainPress } from '@/shared/lib/plain-press';
import styles from './data-table.module.css';

export function PressRow({
  onPress,
  children,
}: {
  onPress: () => void;
  children: ReactNode;
}) {
  function press(event: MouseEvent<HTMLTableRowElement>) {
    if (isPlainPress(event)) onPress();
  }

  return (
    <tr className={styles.openRow} onClick={press}>
      {children}
    </tr>
  );
}

export function PressName({
  onPress,
  children,
}: {
  onPress: () => void;
  children: string;
}) {
  return (
    <button
      type="button"
      className={styles.pressName}
      data-hint={children}
      onClick={onPress}
    >
      {children}
    </button>
  );
}
