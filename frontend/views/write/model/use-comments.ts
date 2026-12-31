'use client';

import { useSearchParams } from 'next/navigation';
import { useState } from 'react';

import {
  commentPagePath,
  type Thread,
  type ThreadPage,
} from '@/entities/comment';
import { useSignal } from '@/features/live-updates';
import { replaceSearchParams } from '@/shared/lib/search-param';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { findQuote, type Quote } from './quote';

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
    const selected = items.find(({ id }) => id === selectedId);
    const quote = selected && quoteOf(selected);
    const start = quote && findQuote(text, quote);
    return quote && typeof start === 'number'
      ? { start, end: start + quote.text.length }
      : null;
  }

  return {
    organizationId,
    postId,
    threads: items.toReversed(),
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
      update((threads) =>
        threads.some(({ id }) => id === thread.id)
          ? threads.map((one) => (one.id === thread.id ? thread : one))
          : [thread, ...threads],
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
