'use client';

import { useEffect, useRef } from 'react';

import { watchHints } from '@/shared/lib/hints';
import styles from './Hints.module.css';

export function Hints() {
  const panel = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (panel.current) return watchHints(panel.current);
  }, []);

  return (
    <div
      ref={panel}
      className={styles.hint}
      popover="manual"
      aria-hidden="true"
    />
  );
}
