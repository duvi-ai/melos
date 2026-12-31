'use client';

import { useEffect, useRef, useState } from 'react';

import { postPath, type Post, type PostVersion } from '@/entities/post';
import { useSignal } from '@/features/live-updates';
import { isApiError } from '@/shared/api/api-error';
import { apiFetch } from '@/shared/api/browser';
import { useSaves } from '@/shared/lib/use-saves';
import { joinTexts } from './join-texts';

type Held = {
  post: Post;
  seen: PostVersion | null;
  topic: string;
  text: string;
  editing: boolean;
  other: Post | null;
};

function textOf(version: PostVersion | null): string {
  return version?.text ?? '';
}

function hold(post: Post, editing: boolean): Held {
  return {
    post,
    seen: post.version,
    topic: post.topic,
    text: textOf(post.version),
    editing,
    other: null,
  };
}

function hasUnsavedText({ text, seen }: Held): boolean {
  return text !== textOf(seen);
}

function hasUnsavedTopic({ topic, post }: Held): boolean {
  return topic.trim() !== post.topic;
}

export function usePost(
  organizationId: string,
  first: Post,
  startsEditing: boolean,
  onChanged: (post: Post) => void,
) {
  const path = postPath(organizationId, first.id);
  const [held, setHeld] = useState(() => hold(first, startsEditing));
  const now = useRef(held);

  function change(next: Partial<Held>) {
    now.current = { ...now.current, ...next };
    setHeld(now.current);
  }

  function receive(post: Post) {
    const { editing, text, topic } = now.current;
    const latest = textOf(post.version);
    const keepsText =
      text !== latest && (editing || hasUnsavedText(now.current));
    change({
      post,
      topic: hasUnsavedTopic(now.current) ? topic : post.topic,
      ...(keepsText ? {} : { seen: post.version, text: latest }),
    });
    onChanged(post);
  }

  async function writeTopic() {
    if (!hasUnsavedTopic(now.current)) return;
    const post = await apiFetch<Post>(path, {
      method: 'PATCH',
      body: JSON.stringify({ topic: now.current.topic.trim() }),
      keepalive: true,
    });
    receive(post);
  }

  async function writeText() {
    if (!hasUnsavedText(now.current) || now.current.other) return;
    const { text, seen } = now.current;
    try {
      const post = await apiFetch<Post>(`${path}/text`, {
        method: 'PUT',
        body: JSON.stringify({
          text,
          based_on: seen && {
            version_id: seen.id,
            updated_at: seen.updated_at,
          },
        }),
        keepalive: true,
      });
      change({ seen: post.version });
      receive(post);
    } catch (error) {
      if (!isApiError(error) || error.code !== 'POST_CHANGED') throw error;
      const other = await apiFetch<Post>(path);
      receive(other);
      change({ other });
    }
  }

  const { inOrder, error, saveNow, saveSoon, wait } = useSaves(
    hasUnsavedText(held) || hasUnsavedTopic(held),
    async () => {
      await writeTopic();
      await writeText();
    },
    'Unable to save.',
  );

  async function reload() {
    try {
      receive(await inOrder(() => apiFetch<Post>(path)));
    } catch {
      return;
    }
  }

  useSignal('post', (id) => {
    if (id === first.id) void reload();
  });

  const given = useRef(first);
  useEffect(() => {
    if (given.current === first) return;
    given.current = first;
    if (first !== now.current.post) void reload();
  });

  async function act(call: () => Promise<Post>) {
    void saveNow();
    receive(await inOrder(call));
  }

  function settle(text: string, editing: boolean) {
    const { other } = now.current;
    if (!other) return;
    change({ seen: other.version, text, editing, other: null });
    void saveNow();
  }

  return {
    ...held,
    unsaved: hasUnsavedText(held) || hasUnsavedTopic(held),
    changedElsewhere: textOf(held.post.version) !== textOf(held.seen),
    error,
    inOrder,
    act,
    saveNow,
    saveSoon,
    wait,
    setTopic: (topic: string) => change({ topic }),
    setText: (text: string) => change({ text }),
    edit: () => change({ editing: true }),
    finish: () => {
      change({ editing: false });
      void saveNow();
      void reload();
    },
    keepMine: () => settle(now.current.text, false),
    keepOther: () => settle(textOf(now.current.other?.version ?? null), false),
    keepBoth: () =>
      settle(
        joinTexts(now.current.text, textOf(now.current.other?.version ?? null)),
        true,
      ),
  };
}
