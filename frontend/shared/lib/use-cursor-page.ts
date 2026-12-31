'use client';

import {
  useCallback,
  useEffect,
  useEffectEvent,
  useRef,
  useState,
} from 'react';

import { apiFetch } from '@/shared/api/browser';
import { nextCursor, type CursorPage } from '@/shared/api/cursor';
import { coalesce } from './coalesce';
import { useRequest } from './use-request';

function unique<Item>(items: Item[], identify: (item: Item) => string) {
  const seen = new Set<string>();
  return items.filter((item) => {
    const id = identify(item);
    if (seen.has(id)) return false;
    seen.add(id);
    return true;
  });
}

export function useCursorPage<Item, Page extends CursorPage>({
  first,
  select,
  identify,
  path,
  fallbackError,
}: {
  first: Page;
  select: (page: Page) => Item[];
  identify: (item: Item) => string;
  path: (cursor?: string) => string;
  fallbackError: string;
}) {
  const source = path();
  const listOf = (page: Page) => ({
    seed: page,
    source,
    items: select(page),
    cursor: nextCursor(page),
  });
  const [list, setList] = useState(() => listOf(first));
  const { pending, error, run, clear } = useRequest();

  const changes = useRef(0);
  const latest = useRef({ list, select, identify, path });
  useEffect(() => {
    latest.current = { list, select, identify, path };
  });

  if (list.seed !== first) {
    clear();
    setList(
      list.source === source && list.items.length > select(first).length
        ? { ...list, seed: first }
        : listOf(first),
    );
  }

  async function loadMore() {
    const { seed, cursor } = list;
    if (!cursor) return;

    const page = await run(() => apiFetch<Page>(path(cursor)), fallbackError);
    if (!page.ok) return;

    changes.current += 1;
    setList((current) =>
      current.seed === seed && current.cursor === cursor
        ? {
            ...current,
            items: unique([...current.items, ...select(page.value)], identify),
            cursor: nextCursor(page.value),
          }
        : current,
    );
  }

  const flight = useRef<(() => void) | null>(null);
  useEffect(() => {
    flight.current = coalesce(async () => {
      const { list: shown, select, identify, path } = latest.current;
      const changesBefore = changes.current;
      let items: Item[] = [];
      let cursor: string | null = null;
      try {
        do {
          const page: Page = await apiFetch<Page>(path(cursor ?? undefined));
          items = unique([...items, ...select(page)], identify);
          cursor = nextCursor(page);
        } while (cursor && items.length < latest.current.list.items.length);
      } catch {
        return;
      }

      if (changes.current !== changesBefore) {
        flight.current?.();
        return;
      }

      setList((current) =>
        current.seed === shown.seed ? { ...current, items, cursor } : current,
      );
    });
    return () => {
      flight.current = null;
    };
  }, []);

  const revalidate = useCallback(() => flight.current?.(), []);

  const outdated = list.items.length > select(list.seed).length;
  const checkAgain = useEffectEvent(() => {
    if (outdated) revalidate();
  });
  useEffect(() => checkAgain(), [list.seed]);

  const update = useCallback((change: (items: Item[]) => Item[]) => {
    changes.current += 1;
    setList((current) => ({ ...current, items: change(current.items) }));
  }, []);

  return {
    items: list.items,
    cursor: list.cursor,
    pending,
    error,
    loadMore,
    revalidate,
    update,
  };
}
