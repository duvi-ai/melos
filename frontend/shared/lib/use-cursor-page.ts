'use client';

import { useCallback, useEffect, useRef, useState } from 'react';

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
  const listOf = (page: Page) => ({
    seed: page,
    items: select(page),
    cursor: nextCursor(page),
  });
  const [list, setList] = useState(() => listOf(first));
  const { pending, error, run, clear } = useRequest();

  const latest = useRef({ list, select, identify, path });
  useEffect(() => {
    latest.current = { list, select, identify, path };
  });

  if (list.seed !== first) {
    clear();
    setList(listOf(first));
  }

  async function loadMore() {
    const { seed, cursor } = list;
    if (!cursor) return;

    const page = await run(() => apiFetch<Page>(path(cursor)), fallbackError);
    if (!page.ok) return;

    setList((current) =>
      current.seed === seed && current.cursor === cursor
        ? {
            seed,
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

      setList((current) =>
        current.seed === shown.seed
          ? { seed: shown.seed, items, cursor }
          : current,
      );
    });
    return () => {
      flight.current = null;
    };
  }, []);

  const revalidate = useCallback(() => flight.current?.(), []);

  const update = useCallback(
    (change: (items: Item[]) => Item[]) =>
      setList((current) => ({ ...current, items: change(current.items) })),
    [],
  );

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
