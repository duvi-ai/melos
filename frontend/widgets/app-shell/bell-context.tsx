'use client';

import { createContext, use, useState, type ReactNode } from 'react';

import {
  bellPagePath,
  bellPath,
  type BellEntry,
  type BellPage,
} from '@/entities/bell';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { parseTimestamp } from '@/shared/lib/calendar';
import { useCursorPage } from '@/shared/lib/use-cursor-page';

function timeOf(moment: string | null): number {
  return moment ? parseTimestamp(moment).getTime() : 0;
}

function useBellState(organizationId: string, first: BellPage) {
  const { items, cursor, pending, error, loadMore, revalidate } = useCursorPage<
    BellEntry,
    BellPage
  >({
    first,
    select: ({ entries }) => entries,
    identify: ({ id }) => id,
    path: (next) => bellPagePath(organizationId, next),
    fallbackError: 'Unable to load older notifications. Try again.',
  });
  const [seenUntil, setSeenUntil] = useState(0);
  const [newSince, setNewSince] = useState<number | null>(null);
  const openedAt = Math.max(seenUntil, timeOf(first.opened_at));
  const isAfter = (moment: number) => (entry: BellEntry) =>
    timeOf(entry.created_at) > moment;

  useSignal('comment', revalidate);

  function markSeen() {
    if (!items.some(isAfter(openedAt))) return;
    setSeenUntil(timeOf(items[0].created_at));
    void apiFetch(`${bellPath(organizationId)}/opened`, {
      method: 'POST',
    }).catch(() => null);
  }

  return {
    entries: items,
    more: cursor !== null,
    pending,
    error,
    loadMore,
    newCount: items.filter(isAfter(openedAt)).length,
    isNew: isAfter(newSince ?? openedAt),
    open: () => {
      setNewSince(openedAt);
      markSeen();
      revalidate();
    },
    close: () => {
      setNewSince(null);
      markSeen();
    },
  };
}

const BellContext = createContext<ReturnType<typeof useBellState> | null>(null);

export function BellProvider({
  organizationId,
  first,
  children,
}: {
  organizationId: string;
  first: BellPage;
  children: ReactNode;
}) {
  const bell = useBellState(organizationId, first);
  return <BellContext value={bell}>{children}</BellContext>;
}

export function useBell() {
  const context = use(BellContext);
  if (!context) throw new Error('useBell must be used inside BellProvider');
  return context;
}
