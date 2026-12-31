'use client';

import { usePathname, useRouter } from 'next/navigation';
import {
  createContext,
  use,
  useCallback,
  useEffect,
  useEffectEvent,
  useRef,
  type ReactNode,
} from 'react';

import { isApiError } from '@/shared/api/api-error';
import { apiFetch } from '@/shared/api/browser';
import { openEvents } from '@/shared/api/events';

const KINDS = [
  'organization',
  'profile',
  'member',
  'update',
  'post',
  'launch',
  'comment',
  'note',
  'message',
  'reply',
] as const;
const FIRST_WAIT_MS = 1000;
const LONGEST_WAIT_MS = 30_000;

type Kind = (typeof KINDS)[number];
type Handle = (id: string, content: unknown) => void;
type Listener = { kind: Kind; handle: Handle };
type Listen = (listener: Listener) => () => void;

const LiveUpdatesContext = createContext<Listen | null>(null);

function isSignal(data: unknown): data is { id: string } {
  return typeof data === 'object' && data !== null && 'id' in data;
}

export function LiveUpdates({
  organizationId,
  children,
}: {
  organizationId: string;
  children: ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const listeners = useRef(new Set<Listener>());
  const changed = useRef(false);

  const listen = useCallback<Listen>((listener) => {
    const all = listeners.current;
    all.add(listener);
    return () => {
      all.delete(listener);
    };
  }, []);

  const loadAgain = useEffectEvent(() => router.refresh());

  const loadKeptPage = useEffectEvent(() => {
    if (window.location.pathname === pathname || !changed.current) return;
    changed.current = false;
    router.refresh();
  });

  useEffect(() => {
    const onPopState = () => loadKeptPage();
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    const path = `/organizations/${organizationId}`;
    let opened = false;
    let wait = FIRST_WAIT_MS;
    let timer: number | undefined;
    let close: () => void;
    let left = false;

    const handlers = Object.fromEntries(
      KINDS.map((kind) => [
        kind,
        (data: unknown) => {
          if (!isSignal(data)) return;
          changed.current = true;
          for (const listener of listeners.current)
            if (listener.kind === kind) listener.handle(data.id, data);
        },
      ]),
    );

    function onOpen() {
      wait = FIRST_WAIT_MS;
      if (opened) loadAgain();
      opened = true;
    }

    async function onClosed() {
      try {
        await apiFetch(path);
      } catch (error) {
        if (isApiError(error) && error.status === 404) {
          window.location.reload();
          return;
        }
      }
      if (left) return;
      timer = window.setTimeout(connect, wait * (1 + Math.random() / 2));
      wait = Math.min(wait * 2, LONGEST_WAIT_MS);
    }

    function connect() {
      close = openEvents(
        `${path}/events`,
        handlers,
        onOpen,
        () => void onClosed(),
      );
    }

    connect();
    return () => {
      left = true;
      window.clearTimeout(timer);
      close();
    };
  }, [organizationId]);

  return <LiveUpdatesContext value={listen}>{children}</LiveUpdatesContext>;
}

export function useSignal(kind: Kind, handle: Handle) {
  const listen = use(LiveUpdatesContext);
  const onSignal = useEffectEvent(handle);

  useEffect(
    () => listen?.({ kind, handle: (id, content) => onSignal(id, content) }),
    [listen, kind],
  );
}
