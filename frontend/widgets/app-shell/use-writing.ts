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

export function useWriting(organizationId: string) {
  const path = `${messagesPath(organizationId)}/writing`;
  const [writing, setWriting] = useState<Writing | null>(null);
  const known = useRef<Writing | null>(null);
  const flight = useRef<(() => void) | null>(null);

  function show(next: Writing) {
    known.current = next;
    setWriting(next);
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
    const { number, clear, doing, text } = content as WritingPiece;
    const current =
      known.current?.message_id === id && number !== 1 ? known.current : null;
    if (current && number <= current.number) return;
    if (clear) show({ message_id: id, number, doing, text });
    else if (current && number === current.number + 1)
      show({ message_id: id, number, doing, text: current.text + text });
    else load();
  });

  return { writing, load };
}
