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
  const { writing, load: loadWriting } = useWriting(organizationId);
  const sender = useRequest();
  const retrier = useRequest();
  const [sending, setSending] = useState<string | null>(null);
  const [sentCount, setSentCount] = useState(0);
  const [seenUntil, setSeenUntil] = useState(0);
  const [answeredBefore] = useState(
    () => first.messages.find(({ role }) => role === 'agent')?.id,
  );

  const receive = useEffectEvent((page: MessagePage) => {
    const oldest = page.messages.at(-1)?.id ?? '';
    const reachesShown = !page.has_more || items.some(({ id }) => id >= oldest);
    if (reachesShown) update((shown) => merge(page.messages, shown));
    else setSeed(page);
  });

  const flight = useRef<(() => void) | null>(null);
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

  async function send(content: string) {
    setSending(content);
    setSentCount((count) => count + 1);
    const result = await sender.run(
      () =>
        apiFetch<Message>(path, {
          method: 'POST',
          body: JSON.stringify({
            text: content,
            ...(about && { post_id: about.postId }),
          }),
        }),
      'Unable to send. Try again.',
    );
    setSending(null);
    if (result.ok)
      update((shown) =>
        shown.some(({ id }) => id === result.value.id)
          ? shown
          : [result.value, ...shown],
      );
    return result.ok;
  }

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

  return {
    items,
    more: cursor !== null,
    pending,
    error,
    loadMore,
    writing: isWriting ? writing : null,
    waitsFor: waits ? asked : undefined,
    heard: answered?.id === answeredBefore ? undefined : answered,
    hasNew: hasNew && !open,
    about,
    sending,
    sentCount,
    sendError: sender.error,
    send,
    retry,
    retrying: retrier.pending,
    retryError: retrier.error,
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
