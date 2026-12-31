import { Check, Copy, Redo2, Undo2 } from 'lucide-react';
import type { ReactNode } from 'react';

import { MOST_POST_CHARACTERS } from '@/entities/post';
import { Button } from '@/shared/ui/action/Button';
import { IconButton } from '@/shared/ui/action/IconButton';
import styles from './write.module.css';

const COUNT_FROM = 300;

export function EditorBar({
  status,
  text,
  editing,
  pending,
  onRetry,
  onUndo,
  onRedo,
  onToggle,
  onCopy,
  onPosted,
}: {
  status: ReactNode;
  text: string;
  editing: boolean;
  pending: boolean;
  onRetry: (() => void) | null;
  onUndo: (() => void) | null;
  onRedo: (() => void) | null;
  onToggle: () => void;
  onCopy: (() => void) | null;
  onPosted: (() => void) | null;
}) {
  const left = MOST_POST_CHARACTERS - text.length;

  return (
    <div className={styles.bar}>
      <p className={styles.status} role="status">
        {status}
      </p>
      {onRetry && (
        <Button size="small" onClick={onRetry}>
          Retry
        </Button>
      )}
      {left < COUNT_FROM && (
        <span className={styles.count} data-over={left < 0 || undefined}>
          {left < 0 ? `${-left} too many` : `${left} left`}
        </span>
      )}
      {editing && (
        <>
          <IconButton
            label="Undo"
            disabled={!onUndo}
            onClick={() => onUndo?.()}
          >
            <Undo2 aria-hidden="true" />
          </IconButton>
          <IconButton
            label="Redo"
            disabled={!onRedo}
            onClick={() => onRedo?.()}
          >
            <Redo2 aria-hidden="true" />
          </IconButton>
        </>
      )}
      <Button variant={editing ? 'primary' : 'secondary'} onClick={onToggle}>
        {editing ? 'Done' : 'Edit text'}
      </Button>
      {!editing &&
        onCopy &&
        (onPosted ? (
          <Button variant="primary" pending={pending} onClick={onPosted}>
            <Check aria-hidden="true" />
            I’ve posted it
          </Button>
        ) : (
          <Button
            variant="primary"
            disabled={!text.trim() || left < 0}
            onClick={onCopy}
          >
            <Copy aria-hidden="true" />
            Copy post
          </Button>
        ))}
    </div>
  );
}
