'use client';

import { useCallback, useEffect, useRef, useState } from 'react';

import {
  messagesPath,
  type Writing,
  type WritingPiece,
} from '@/entities/message';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { coalesce } from '@/shared/lib/coalesce';

function think(
  thinking: Writing['thinking'],
  { clear, doing, thought }: WritingPiece,
): Writing['thinking'] {
  const last = thinking.at(-1);
  const thoughts: Writing['thinking'] = !thought
    ? thinking
    : last?.kind === 'thought'
      ? [...thinking.slice(0, -1), { ...last, text: last.text + thought }]
      : [...thinking, { kind: 'thought', text: thought }];
  return clear && doing
    ? [...thoughts, { kind: 'step', text: doing }]
    : thoughts;
}

function add(
  current: Writing | null,
  id: string,
  piece: WritingPiece,
): Writing | null {
  const { number, clear, doing, text, seconds } = piece;
  const starts = clear && !doing;
  if (!starts && number !== (current?.number ?? 0) + 1) return null;
  return {
    message_id: id,
    number,
    doing,
    seconds,
    text: clear ? text : (current?.text ?? '') + text,
    thinking: think(starts ? [] : (current?.thinking ?? []), piece),
  };
}

export function useWriting(organizationId: string) {
  const path = `${messagesPath(organizationId)}/writing`;
  const [written, setWritten] = useState<Record<string, Writing>>({});
  const [writing, setWriting] = useState<Writing | null>(null);
  const known = useRef<Writing | null>(null);
  const flight = useRef<(() => void) | null>(null);

  function show(next: Writing) {
    known.current = next;
    setWriting(next);
    setWritten((current) => ({ ...current, [next.message_id]: next }));
  }

  useEffect(() => {
    flight.current = coalesce(async () => {
      try {
        const { writing: found } = await apiFetch<{ writing: Writing | null }>(
          path,
        );
        const current = known.current;
        const isOlder =
          current?.message_id === found?.message_id &&
          (current?.number ?? 0) >= (found?.number ?? 0);
        if (found && !isOlder) show(found);
      } catch {
        return;
      }
    });
    return () => {
      flight.current = null;
    };
  }, [path]);

  const load = useCallback(() => flight.current?.(), []);

  useSignal('reply', (id, content) => {
    const piece = content as WritingPiece;
    const current =
      known.current?.message_id === id && piece.number !== 1
        ? known.current
        : null;
    if (current && piece.number <= current.number) return;
    const next = add(current, id, piece);
    if (next) show(next);
    else load();
  });

  return { writing, written, load };
}
