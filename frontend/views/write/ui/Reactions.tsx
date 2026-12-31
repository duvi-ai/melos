import { type ReactNode, type RefObject } from 'react';

import {
  REACTIONS,
  type Reaction,
  type ReactionKind,
} from '@/entities/comment';
import { anchorBelowStart } from '@/shared/lib/anchor';
import { useAnchored } from '@/shared/lib/use-anchored';
import styles from './comments.module.css';

function hasReacted(reaction: Reaction, personId: string): boolean {
  return reaction.people.some(({ id }) => id === personId);
}

export function ReactionPill({
  personId,
  reactions,
  pickerId,
  onOpen,
}: {
  personId: string;
  reactions: Reaction[];
  pickerId: string;
  onOpen: (trigger: HTMLElement) => void;
}): ReactNode {
  if (reactions.length === 0) return null;

  const shown = REACTIONS.flatMap(({ kind, emoji }) => {
    const found = reactions.find((reaction) => reaction.kind === kind);
    return found ? [{ ...found, emoji }] : [];
  });
  const who = shown
    .map(
      ({ emoji, people }) =>
        `${emoji} ${people.map(({ name }) => name).join(', ')}`,
    )
    .join('\n');

  return (
    <button
      type="button"
      className={styles.pill}
      data-mine={
        shown.some((reaction) => hasReacted(reaction, personId)) || undefined
      }
      popoverTarget={pickerId}
      data-hint={who}
      aria-label={`Reactions: ${who}`}
      onClick={(event) => onOpen(event.currentTarget)}
    >
      {shown.map(({ kind, emoji }) => (
        <span key={kind}>{emoji}</span>
      ))}
      {shown.reduce((sum, { people }) => sum + people.length, 0)}
    </button>
  );
}

export function ReactionPicker({
  id,
  personId,
  reactions,
  trigger,
  onChoose,
}: {
  id: string;
  personId: string;
  reactions: Reaction[];
  trigger: RefObject<HTMLElement | null>;
  onChoose: (kind: ReactionKind, reacted: boolean) => void;
}) {
  const anchor = useAnchored(trigger, anchorBelowStart);

  return (
    <div
      id={id}
      className={styles.picker}
      role="group"
      aria-label="React"
      popover="auto"
      onBeforeToggle={anchor}
      onToggle={(event) => {
        if (event.newState === 'open')
          event.currentTarget.querySelector('button')?.focus();
      }}
    >
      {REACTIONS.map(({ kind, emoji, label }) => {
        const found = reactions.find((reaction) => reaction.kind === kind);
        const reacted = found !== undefined && hasReacted(found, personId);
        return (
          <button
            key={kind}
            type="button"
            aria-label={label}
            data-hint={label}
            aria-pressed={reacted}
            popoverTarget={id}
            popoverTargetAction="hide"
            onClick={() => onChoose(kind, reacted)}
          >
            {emoji}
          </button>
        );
      })}
    </div>
  );
}
