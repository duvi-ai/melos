'use client';

import { useRef, useState } from 'react';

import type { Message } from '@/entities/message';
import { apiFetch } from '@/shared/api/browser';
import { serial } from '@/shared/lib/serial';

export type Send = {
  key: string;
  text: string;
  postId: string | null;
  failed: boolean;
};

export function useSends(
  path: string,
  postId: string | null,
  onSent: (message: Message) => void,
  onSettled: () => void,
) {
  const [sends, setSends] = useState<Send[]>([]);
  const [sentCount, setSentCount] = useState(0);
  const [inOrder] = useState(serial);
  const waiting = useRef(0);

  async function deliver({ key, text, postId }: Send) {
    waiting.current += 1;
    try {
      const message = await inOrder(() =>
        apiFetch<Message>(path, {
          method: 'POST',
          body: JSON.stringify({
            text,
            send_key: key,
            ...(postId && { post_id: postId }),
          }),
        }),
      );
      onSent(message);
      setSends((current) => current.filter((send) => send.key !== key));
    } catch {
      setSends((current) =>
        current.map((send) =>
          send.key === key ? { ...send, failed: true } : send,
        ),
      );
    } finally {
      waiting.current -= 1;
      if (waiting.current === 0) onSettled();
    }
  }

  function send(text: string) {
    const next = { key: crypto.randomUUID(), text, postId, failed: false };
    setSends((current) => [...current, next]);
    setSentCount((count) => count + 1);
    void deliver(next);
  }

  function sendAgain(key: string) {
    const again = sends.find((send) => send.key === key && send.failed);
    if (!again) return;
    const next = { ...again, failed: false };
    setSends((current) => [
      ...current.filter((send) => send.key !== key),
      next,
    ]);
    void deliver(next);
  }

  return {
    sends,
    isSending: () => waiting.current > 0,
    sentCount,
    send,
    sendAgain,
  };
}
