'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useRef, useState, useTransition } from 'react';

import { useSaves } from './use-saves';

type Value = string | string[];

type Held<T> = {
  value: T;
  saved: T;
  saves: number;
  problem: string | null;
};

function isSame(one: Value, other: Value): boolean {
  return JSON.stringify(one) === JSON.stringify(other);
}

export function useAutosave<T extends Value>(
  given: T,
  write: (value: T) => Promise<unknown>,
  check: (value: T) => string | null,
) {
  const router = useRouter();
  const [refreshing, startRefresh] = useTransition();
  const [held, setHeld] = useState<Held<T>>({
    value: given,
    saved: given,
    saves: 0,
    problem: null,
  });
  const now = useRef(held);
  const received = useRef(given);
  const editing = useRef(false);

  function change(next: Partial<Held<T>>) {
    now.current = { ...now.current, ...next };
    setHeld(now.current);
  }

  const { error, saveNow } = useSaves(
    !isSame(held.value, held.saved),
    async () => {
      const { value, saved, saves } = now.current;
      const problem = isSame(value, saved) ? null : check(value);
      change({ problem });
      if (problem || isSame(value, saved)) return;
      await write(value);
      change({ saved: value, saves: saves + 1 });
      startRefresh(() => router.refresh());
    },
    'Unable to save. Your text is still here. Try again.',
  );

  function receive() {
    if (editing.current || isSame(received.current, given)) return;
    received.current = given;
    const { value, saved } = now.current;
    change({ saved: given, ...(isSame(value, saved) ? { value: given } : {}) });
  }

  useEffect(() => {
    if (!refreshing) receive();
  });

  function edit(value: T) {
    editing.current = true;
    change({ value });
  }

  function finish(value: T) {
    change({ value });
    editing.current = false;
    void saveNow();
  }

  return {
    value: held.value,
    error: held.problem ?? error,
    saves: isSame(held.value, held.saved) ? held.saves : 0,
    edit,
    finish,
  };
}
