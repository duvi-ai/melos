'use client';

import type { MouseEvent, ReactNode } from 'react';

import styles from './data-table.module.css';

const INTERACTIVE = 'a, button, input, select, textarea, label, [popover]';

export function PressRow({
  onPress,
  children,
}: {
  onPress: () => void;
  children: ReactNode;
}) {
  function press(event: MouseEvent<HTMLTableRowElement>) {
    if ((event.target as Element).closest(INTERACTIVE)) return;
    if (window.getSelection()?.isCollapsed === false) return;
    onPress();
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
      title={children}
      onClick={onPress}
    >
      {children}
    </button>
  );
}
