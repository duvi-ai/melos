'use client';

import {
  createContext,
  use,
  useEffect,
  useEffectEvent,
  useRef,
  useState,
  type ReactNode,
} from 'react';

import {
  messagePagePath,
  messagesPath,
  undoPath,
  type Action,
  type Message,
  type MessagePage,
} from '@/entities/message';
import { useChat } from '@/features/chat';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { timeOf } from '@/shared/lib/calendar';
import { coalesce } from '@/shared/lib/coalesce';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { useRequest } from '@/shared/lib/use-request';
import { useSends } from './use-sends';
import { useWriting } from './use-writing';

function merge(newest: Message[], items: Message[]): Message[] {
  const oldest = newest.at(-1)?.id ?? '';
  return [...newest, ...items.filter(({ id }) => id < oldest)];
}

function useMessagesState(organizationId: string, first: MessagePage) {
  const { open, about } = useChat();
  const path = messagesPath(organizationId);
  const [seed, setSeed] = useState(first);
  const { items, cursor, pending, error, loadMore, update } = useCursorPage<
    Message,
    MessagePage
  >({
    first: seed,
    select: ({ messages }) => messages,
    identify: ({ id }) => id,
    path: (next) => messagePagePath(organizationId, next),
    fallbackError: 'Unable to load older messages. Try again.',
  });
  const { writing, written, load: loadWriting } = useWriting(organizationId);
  const retrier = useRequest();
  const undoer = useRequest();
  const [undoOf, setUndoOf] = useState<string | null>(null);
  const [seenUntil, setSeenUntil] = useState(0);
  const [answeredBefore] = useState(
    () => first.messages.find(({ role }) => role === 'agent')?.id,
  );

  const flight = useRef<(() => void) | null>(null);
  const { sends, isSending, sentCount, send, sendAgain } = useSends(
    path,
    about?.postId ?? null,
    (message) =>
      update((shown) =>
        shown.some(({ id }) => id === message.id) ? shown : [message, ...shown],
      ),
    () => flight.current?.(),
  );

  const receive = useEffectEvent((page: MessagePage) => {
    if (isSending()) return;
    const oldest = page.messages.at(-1)?.id ?? '';
    const reachesShown = !page.has_more || items.some(({ id }) => id >= oldest);
    if (reachesShown) update((shown) => merge(page.messages, shown));
    else setSeed(page);
  });

  useEffect(() => {
    flight.current = coalesce(async () => {
      try {
        receive(await apiFetch<MessagePage>(messagePagePath(organizationId)));
      } catch {
        return;
      }
    });
    return () => {
      flight.current = null;
    };
  }, [organizationId]);

  useSignal('message', () => flight.current?.());

  useEffect(() => {
    flight.current?.();
    loadWriting();
  }, [first, loadWriting]);

  const asked = items.find(({ role }) => role === 'person');
  const answered = items.find(({ role }) => role === 'agent');
  const waits = Boolean(asked && !asked.reply_id && !asked.failed);
  const isWriting = items.some(
    ({ id, reply_id, failed }) =>
      id === writing?.message_id && !reply_id && !failed,
  );
  const openedAt = Math.max(seenUntil, timeOf(first.opened_at));
  const newest = timeOf(answered?.created_at ?? null);
  const hasNew = newest > openedAt;

  useEffect(() => {
    if (!open || !hasNew) return;
    apiFetch(`${path}/opened`, { method: 'POST' })
      .then(() => setSeenUntil(newest))
      .catch(() => null);
  }, [open, hasNew, newest, path]);

  async function retry(messageId: string) {
    const result = await retrier.run(
      () => apiFetch<Message>(`${path}/${messageId}/retry`, { method: 'POST' }),
      'Unable to try again.',
    );
    if (result.ok)
      update((shown) =>
        shown.map((message) =>
          message.id === messageId ? { ...message, failed: false } : message,
        ),
      );
  }

  async function undo(messageId: string, actionId: string) {
    setUndoOf(messageId);
    const result = await undoer.run(
      () =>
        apiFetch<Action>(undoPath(organizationId, actionId), {
          method: 'POST',
        }),
      'Unable to undo. Try again.',
    );
    if (result.ok)
      update((shown) =>
        shown.map((message) => ({
          ...message,
          actions: message.actions.map((action) =>
            action.id === actionId ? result.value : action,
          ),
        })),
      );
  }

  return {
    items,
    more: cursor !== null,
    pending,
    error,
    loadMore,
    writing: isWriting ? writing : null,
    written,
    waitsFor: waits ? asked : undefined,
    heard: answered?.id === answeredBefore ? undefined : answered,
    hasNew: hasNew && !open,
    about,
    sends,
    sentCount,
    send,
    sendAgain,
    retry,
    retrying: retrier.pending,
    retryError: retrier.error,
    undo,
    undoing: undoer.pending,
    undoFailed:
      undoOf && undoer.error ? { id: undoOf, text: undoer.error } : null,
  };
}

const MessagesContext = createContext<ReturnType<
  typeof useMessagesState
> | null>(null);

export function MessagesProvider({
  organizationId,
  first,
  children,
}: {
  organizationId: string;
  first: MessagePage;
  children: ReactNode;
}) {
  const messages = useMessagesState(organizationId, first);
  return <MessagesContext value={messages}>{children}</MessagesContext>;
}

export function useMessages() {
  const context = use(MessagesContext);
  if (!context)
    throw new Error('useMessages must be used inside MessagesProvider');
  return context;
}
