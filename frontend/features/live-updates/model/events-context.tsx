'use client';

import { useRouter } from 'next/navigation';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  type ReactNode,
} from 'react';

import { backendPath } from '@/shared/api/browser';
import { openEvents } from '@/shared/api/events';

type SignalHandler = (data: unknown) => void;

type EventsBus = {
  subscribe: (kind: string, handler: SignalHandler) => () => void;
};

const SIGNAL_KINDS = [
  'member',
  'update',
  'post',
  'comment',
  'launch',
  'message',
  'reply',
  'note',
] as const;

const MIN_RETRY_MS = 1000;
const MAX_RETRY_MS = 30000;

const LiveEventsContext = createContext<EventsBus | null>(null);

export function LiveEventsProvider({
  organizationId,
  children,
}: {
  organizationId: string;
  children: ReactNode;
}) {
  const router = useRouter();
  const listenersRef = useRef(new Map<string, Set<SignalHandler>>());

  const subscribe = useCallback((kind: string, handler: SignalHandler) => {
    const map = listenersRef.current;
    let bucket = map.get(kind);
    if (!bucket) {
      bucket = new Set();
      map.set(kind, bucket);
    }
    bucket.add(handler);
    return () => {
      bucket.delete(handler);
      if (bucket.size === 0) map.delete(kind);
    };
  }, []);

  useEffect(() => {
    let active = true;
    let connectedBefore = false;
    let retryMs = MIN_RETRY_MS;
    let closeCurrent: (() => void) | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const handlers: Record<string, SignalHandler> = {};
    for (const kind of SIGNAL_KINDS) {
      handlers[kind] = (data) => {
        const bucket = listenersRef.current.get(kind);
        if (!bucket) return;
        for (const handler of bucket) handler(data);
      };
    }

    function scheduleRetry() {
      if (!active) return;
      const jitter = Math.floor(Math.random() * 500);
      const wait = retryMs + jitter;
      retryMs = Math.min(retryMs * 2, MAX_RETRY_MS);
      timer = setTimeout(connect, wait);
    }

    function connect() {
      if (!active) return;
      closeCurrent = openEvents(
        `/organizations/${encodeURIComponent(organizationId)}/events`,
        handlers,
        () => {
          retryMs = MIN_RETRY_MS;
          if (connectedBefore) {
            router.refresh();
          }
          connectedBefore = true;
        },
        () => {
          closeCurrent?.();
          closeCurrent = null;
          if (!active) return;
          void fetch(backendPath('/me'), { cache: 'no-store' })
            .then((response) => {
              if (!active) return;
              if (response.status === 401) {
                router.refresh();
                return;
              }
              scheduleRetry();
            })
            .catch(() => {
              scheduleRetry();
            });
        },
      );
    }

    connect();

    return () => {
      active = false;
      if (timer !== null) clearTimeout(timer);
      closeCurrent?.();
      closeCurrent = null;
    };
  }, [organizationId, router]);

  return (
    <LiveEventsContext value={{ subscribe }}>{children}</LiveEventsContext>
  );
}

export function useSignal(kind: string, handle: SignalHandler): void {
  const bus = useContext(LiveEventsContext);
  const handleRef = useRef(handle);

  useEffect(() => {
    handleRef.current = handle;
  }, [handle]);

  useEffect(() => {
    if (!bus) return;
    return bus.subscribe(kind, (data) => handleRef.current(data));
  }, [bus, kind]);
}
