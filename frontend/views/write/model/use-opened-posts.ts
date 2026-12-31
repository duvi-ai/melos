'use client';

import { useCallback, useEffect, useRef, useState } from 'react';

import { commentPagePath, type ThreadPage } from '@/entities/comment';
import { postPath, type HistoryPage, type Post } from '@/entities/post';
import { useSignal } from '@/features/live-updates';
import { isApiError } from '@/shared/api/api-error';
import { apiFetch } from '@/shared/api/browser';

export type OpenedPost = {
  post: Post;
  comments: ThreadPage;
  history: HistoryPage | null;
};

type ReadPost = OpenedPost | 'gone' | 'failed';

const NO_COMMENTS: ThreadPage = {
  comments: [],
  has_more: false,
  next_offset_id: null,
};

export function useOpenedPosts(
  organizationId: string,
  askedId: string | null,
  first: OpenedPost | null,
) {
  const [posts, setPosts] = useState<ReadonlyMap<string, ReadPost>>(() =>
    withFirst(new Map(), askedId, first),
  );
  const [restingId, setRestingId] = useState(first?.post.id ?? null);
  const [given, setGiven] = useState(first);
  const current = useRef(new Set(first ? [first.post.id] : []));
  const openId = askedId ?? restingId;

  if (first !== given) {
    setGiven(first);
    setPosts((before) => withFirst(before, askedId, first));
    if (!askedId) setRestingId(first?.post.id ?? null);
  }

  useEffect(() => {
    current.current = new Set(first ? [first.post.id] : []);
  }, [first]);

  const load = useCallback(
    async (id: string) => {
      if (current.current.has(id)) return;
      const settle = (read: ReadPost) =>
        setPosts((before) =>
          read === 'failed' && typeof before.get(id) === 'object'
            ? before
            : new Map(before).set(id, read),
        );
      try {
        let read: OpenedPost;
        do {
          current.current.add(id);
          const [post, comments] = await Promise.all([
            apiFetch<Post>(postPath(organizationId, id)),
            apiFetch<ThreadPage>(commentPagePath(organizationId, id)),
          ]);
          read = { post, comments, history: null };
        } while (!current.current.has(id));
        settle(read);
      } catch (error) {
        current.current.delete(id);
        settle(isApiError(error) && error.status === 404 ? 'gone' : 'failed');
      }
    },
    [organizationId],
  );

  useEffect(() => {
    if (openId) void load(openId);
  }, [openId, load]);

  const outdate = (id: string) => void current.current.delete(id);
  useSignal('post', outdate);
  useSignal('comment', outdate);

  function start(post: Post) {
    current.current.add(post.id);
    setPosts((before) =>
      new Map(before).set(post.id, {
        post,
        comments: NO_COMMENTS,
        history: null,
      }),
    );
  }

  function change(post: Post) {
    setPosts((before) => {
      const opened = before.get(post.id);
      return typeof opened === 'object'
        ? new Map(before).set(post.id, { ...opened, post })
        : before;
    });
  }

  return {
    openId,
    opened: openId ? posts.get(openId) : undefined,
    load,
    start,
    change,
    rest: setRestingId,
  };
}

function withFirst(
  posts: ReadonlyMap<string, ReadPost>,
  askedId: string | null,
  first: OpenedPost | null,
): ReadonlyMap<string, ReadPost> {
  const next = new Map(posts);
  if (first) next.set(first.post.id, first);
  else if (askedId) next.set(askedId, 'gone');
  return next;
}
