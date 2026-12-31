'use client';

import { useSearchParams } from 'next/navigation';
import { startTransition, useOptimistic, useState } from 'react';

import {
  commentPagePath,
  type Person,
  type Thread,
  type ThreadPage,
} from '@/entities/comment';
import { useSignal } from '@/features/live-updates';
import { replaceSearchParams } from '@/shared/lib/search-param';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { findQuote, type Quote } from './quote';
import type { EarlyChange } from './show-early';

const THREAD_PARAM = 'comment';

export type Mark = { start: number; end: number };

export type Comments = ReturnType<typeof useComments>;

export function quoteOf({ quote, quote_start }: Thread): Quote | null {
  return quote === null || quote_start === null
    ? null
    : { text: quote, start: quote_start };
}

export function useComments(
  organizationId: string,
  postId: string,
  me: Person,
  first: ThreadPage,
) {
  const { items, cursor, pending, error, loadMore, revalidate, update } =
    useCursorPage<Thread, ThreadPage>({
      first,
      select: ({ comments }) => comments,
      identify: ({ id }) => id,
      path: (next) => commentPagePath(organizationId, postId, next),
      fallbackError: 'Unable to load older comments. Try again.',
    });
  const [shown, show] = useOptimistic(items, (threads, change: EarlyChange) =>
    change(threads),
  );
  const [drafts] = useState(() => new Map<string, string>());
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const asked = useSearchParams().get(THREAD_PARAM);
  const [given, setGiven] = useState<string | null>(null);
  const [picked, setPicked] = useState<Quote | null>(null);

  if (asked !== given) {
    setGiven(asked);
    if (asked) setSelectedId(asked);
  }

  useSignal('comment', (id) => {
    if (id === postId) revalidate();
  });

  function markIn(text: string): Mark | null {
    const selected = shown.find(({ id }) => id === selectedId);
    const quote = selected && quoteOf(selected);
    const start = quote && findQuote(text, quote);
    return quote && typeof start === 'number'
      ? { start, end: start + quote.text.length }
      : null;
  }

  function showEarly(change: EarlyChange, call: () => Promise<boolean>) {
    return new Promise<boolean>((resolve, reject) => {
      startTransition(async () => {
        show(change);
        await call().then(resolve, reject);
      });
    });
  }

  return {
    organizationId,
    postId,
    me,
    showEarly,
    threads: shown.toReversed(),
    more: cursor !== null,
    pending,
    error,
    loadMore,
    drafts,
    selectedId,
    select: setSelectedId,
    asked,
    answer: () => replaceSearchParams({ [THREAD_PARAM]: null }),
    picked,
    pick: setPicked,
    markIn,
    receive: (thread: Thread) =>
      startTransition(() =>
        update((threads) =>
          threads.some(({ id }) => id === thread.id)
            ? threads.map((one) => (one.id === thread.id ? thread : one))
            : [thread, ...threads],
        ),
      ),
    refresh: revalidate,
    forget: (commentId: string) =>
      update((threads) =>
        threads
          .filter(({ id }) => id !== commentId)
          .map((thread) => ({
            ...thread,
            replies: thread.replies.filter(({ id }) => id !== commentId),
          })),
      ),
  };
}
