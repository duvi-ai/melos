'use client';

import {
  useCallback,
  useEffect,
  useEffectEvent,
  useRef,
  useState,
} from 'react';

import { isApiError } from '@/shared/api/api-error';
import { serial } from './serial';

const PAUSE_MS = 800;

export function useSaves(
  unsaved: boolean,
  write: () => Promise<void>,
  failure: string,
) {
  const [inOrder] = useState(serial);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number>(undefined);
  const waiting = useRef(false);
  const running = useRef(false);
  const latest = useRef(write);

  useEffect(() => {
    latest.current = write;
  });

  const saveNow = useCallback(async () => {
    window.clearTimeout(timer.current);
    if (waiting.current) return;
    waiting.current = true;
    await inOrder(async () => {
      waiting.current = false;
      running.current = true;
      try {
        await latest.current();
        setError(null);
      } catch (err) {
        setError(isApiError(err) ? err.message : failure);
      } finally {
        running.current = false;
      }
    });
  }, [inOrder, failure]);

  const saveSoon = useCallback(
    (onPause: () => void) => {
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => {
        onPause();
        void saveNow();
      }, PAUSE_MS);
    },
    [saveNow],
  );

  const wait = useCallback(() => window.clearTimeout(timer.current), []);

  const warn = useEffectEvent((event: BeforeUnloadEvent) => {
    if (unsaved && (running.current || error)) event.preventDefault();
  });

  useEffect(() => {
    const onHide = () => {
      if (document.visibilityState === 'hidden') void saveNow();
    };
    const onLeave = (event: BeforeUnloadEvent) => warn(event);
    const onOnline = () => void saveNow();
    document.addEventListener('visibilitychange', onHide);
    window.addEventListener('beforeunload', onLeave);
    window.addEventListener('online', onOnline);
    return () => {
      document.removeEventListener('visibilitychange', onHide);
      window.removeEventListener('beforeunload', onLeave);
      window.removeEventListener('online', onOnline);
      void saveNow();
    };
  }, [saveNow]);

  return { inOrder, error, saveNow, saveSoon, wait };
}
