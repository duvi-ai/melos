'use client';

import { Undo2 } from 'lucide-react';

import { CopyButton } from '@/shared/ui/action/CopyButton';
import { IconButton } from '@/shared/ui/action/IconButton';
import styles from './thread.module.css';

export function TurnTools({
  text,
  pending,
  error,
  onUndo,
}: {
  text: string;
  pending: boolean;
  error: string | null;
  onUndo: (() => void) | null;
}) {
  return (
    <>
      <div className={styles.tools}>
        <CopyButton text={text} label="Copy" />
        {onUndo && (
          <IconButton label="Undo" disabled={pending} onClick={onUndo}>
            <Undo2 aria-hidden="true" />
          </IconButton>
        )}
      </div>
      {error && (
        <p className={styles.failed} role="alert">
          {error}
        </p>
      )}
    </>
  );
}
