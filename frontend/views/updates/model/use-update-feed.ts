'use client';

import { useEffect, useRef, useState } from 'react';

import {
  updatesPath,
  type Update,
  type UpdateFilters,
  type UpdatePage,
} from '@/entities/update';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { coalesce } from '@/shared/lib/coalesce';
import { useCursorPage } from '@/shared/lib/use-cursor-page';

export function useUpdateFeed(
  organizationId: string,
  filters: UpdateFilters,
  first: UpdatePage,
) {
  const path = (cursor?: string) =>
    updatesPath(organizationId, filters, cursor);
  const top = useRef<HTMLDivElement>(null);
  const [atTop, setAtTop] = useState(true);
  const [given, setGiven] = useState(first);
  const [newest, setNewest] = useState(first);
  const [start, setStart] = useState(first);

  if (first !== given) {
    setGiven(first);
    setNewest(first);
  }
  if (atTop && newest !== start) setStart(newest);

  const list = useCursorPage<Update, UpdatePage>({
    first: start,
    select: ({ updates }) => updates,
    identify: ({ id }) => id,
    path,
    fallbackError: 'Unable to load more updates. Try again.',
  });

  const [loadNewest] = useState(() =>
    coalesce(async () => {
      try {
        setNewest(await apiFetch<UpdatePage>(path()));
      } catch {
        return;
      }
    }),
  );
  useSignal('update', loadNewest);
  useSignal('post', loadNewest);

  useEffect(() => {
    const node = top.current;
    if (!node) return;
    const observer = new IntersectionObserver((entries) =>
      setAtTop(entries[entries.length - 1].isIntersecting),
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  const shown = new Set(list.items.map(({ id }) => id));
  const waiting = newest.updates.filter(({ id }) => !shown.has(id)).length;

  function showNewest() {
    top.current?.scrollIntoView({ block: 'center' });
    top.current?.focus({ preventScroll: true });
  }

  function remove(updateId: string) {
    const others = (updates: Update[]) =>
      updates.filter(({ id }) => id !== updateId);
    list.update(others);
    setNewest((page) => ({ ...page, updates: others(page.updates) }));
    top.current?.focus({ preventScroll: true });
  }

  return { ...list, top, waiting, showNewest, remove };
}
