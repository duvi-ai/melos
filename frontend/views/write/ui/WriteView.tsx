'use client';

import { ChevronLeft } from 'lucide-react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';

import type { ThreadPage } from '@/entities/comment';
import {
  postsPath,
  type HistoryPage,
  type Post,
  type PostFilters,
  type PostPage,
  type PostRow,
} from '@/entities/post';
import { useSignal } from '@/features/live-updates';
import { withSearchParams } from '@/shared/lib/search-param';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { Melos } from '@/shared/ui/brand/Melos';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import type { SideTab } from '../model/side-tab';
import { NewPostButton } from './NewPostButton';
import { DeletedPost } from './DeletedPost';
import { PostEditor } from './PostEditor';
import { PostList } from './PostList';
import { PostReader } from './PostReader';
import styles from './write.module.css';

export type OpenedPost = {
  post: Post;
  tab: SideTab;
  comments: ThreadPage;
  history: HistoryPage | null;
};

export function WriteView({
  organizationId,
  personId,
  filters,
  alone,
  today,
  first,
  opened,
  asked,
  welcome,
}: {
  organizationId: string;
  personId: string;
  filters: PostFilters;
  alone: boolean;
  today: string;
  first: PostPage;
  opened: OpenedPost | null;
  asked: boolean;
  welcome: string | null;
}) {
  const router = useRouter();
  const params = useSearchParams();
  const columns = useRef<HTMLDivElement>(null);
  const focusNext = useRef<string | null>(null);
  const [startedId, setStartedId] = useState<string | null>(null);
  const { items, cursor, pending, error, loadMore, revalidate, update } =
    useCursorPage<PostRow, PostPage>({
      first,
      select: ({ posts }) => posts,
      identify: ({ id }) => id,
      path: (next) => postsPath(organizationId, filters, next),
      fallbackError: 'Unable to load more posts. Try again.',
    });

  useSignal('post', () => {
    if (!filters.query) revalidate();
  });

  const openId = opened?.post.id ?? null;
  useEffect(() => {
    if (!focusNext.current) return;
    columns.current
      ?.querySelector<HTMLElement>(`[data-post="${focusNext.current}"]`)
      ?.focus();
    focusNext.current = null;
  }, [openId]);

  const list = withSearchParams(`/write?${params.toString()}`, {
    post: null,
    welcome: null,
  });

  function openNew(post: Post) {
    setStartedId(post.id);
    router.push(`/write?post=${post.id}&tab=details`, { scroll: false });
  }

  function showChange(post: Post) {
    update((rows) => rows.map((row) => (row.id === post.id ? post : row)));
  }

  function leaveDeleted(postId: string) {
    const rows = [
      ...(columns.current?.querySelectorAll<HTMLElement>('[data-post]') ?? []),
    ].map((row) => row.dataset.post ?? null);
    const at = rows.indexOf(postId);
    focusNext.current = rows[at + 1] ?? rows[at - 1] ?? null;
    update((posts) => posts.filter(({ id }) => id !== postId));
    router.replace(list, { scroll: false });
  }

  function openPost({ post, tab, comments, history }: OpenedPost) {
    const shared = { organizationId, personId, today, tab, comments };
    if (post.person.id !== personId)
      return <PostReader key={post.id} {...shared} first={post} />;
    if (post.deleted_at)
      return (
        <DeletedPost
          key={post.id}
          organizationId={organizationId}
          post={post}
        />
      );
    return (
      <PostEditor
        key={post.id}
        {...shared}
        first={post}
        started={post.id === startedId}
        history={history}
        onChanged={showChange}
        onDeleted={() => leaveDeleted(post.id)}
      />
    );
  }

  return (
    <>
      <SiteHeader
        title="Write"
        back={
          asked && (
            <Link
              className={styles.back}
              href={list}
              scroll={false}
              aria-label="Back to posts"
              title="Back to posts"
            >
              <ChevronLeft aria-hidden="true" />
            </Link>
          )
        }
        actions={
          <NewPostButton
            organizationId={organizationId}
            today={today}
            onStarted={openNew}
          />
        }
      />
      <PageBody flush layout="workspace">
        <div
          ref={columns}
          className={styles.columns}
          data-fill
          data-asked={asked || undefined}
          data-welcome={welcome !== null || undefined}
        >
          <PostList
            personId={personId}
            filters={filters}
            alone={alone}
            today={today}
            openId={openId}
            posts={items}
            more={cursor !== null}
            pending={pending}
            error={error}
            onMore={() => void loadMore()}
          />
          <section className={styles.pane} aria-label="Post">
            {opened ? (
              openPost(opened)
            ) : (
              <div className={styles.main}>
                {welcome !== null && <Melos act="cheer" text={welcome} />}
                <EmptyState
                  title={asked ? 'This post isn’t here' : 'No post open'}
                  description={
                    asked
                      ? 'The person who wrote it may have deleted it.'
                      : items.length > 0
                        ? 'Pick one from the list, or start a new one.'
                        : 'Press New post to start your first.'
                  }
                />
              </div>
            )}
          </section>
        </div>
      </PageBody>
    </>
  );
}
