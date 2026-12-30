'use client';

import { useSyncExternalStore } from 'react';

let token: string | null | undefined;
const listeners = new Set<() => void>();

function change(next: string | null) {
  token = next;
  for (const listener of listeners) listener();
}

function takeFromAddress() {
  const { hash, pathname, search } = window.location;
  const found = new URLSearchParams(hash.slice(1)).get('token');
  if (found) window.history.replaceState(null, '', `${pathname}${search}`);
  if (found || token === undefined) change(found);
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  takeFromAddress();
  window.addEventListener('hashchange', takeFromAddress);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('hashchange', takeFromAddress);
  };
}

export function forgetHashToken() {
  change(null);
}

export function useHashToken(): string | null | undefined {
  return useSyncExternalStore(
    subscribe,
    () => token,
    () => undefined,
  );
}
