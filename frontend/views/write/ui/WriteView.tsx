'use client';

import { ChevronLeft } from 'lucide-react';
import { useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';

import type { Person } from '@/entities/comment';
import {
  postsPath,
  type Post,
  type PostFilters,
  type PostPage,
  type PostRow,
} from '@/entities/post';
import { useSignal } from '@/features/live-updates';
import {
  pushSearchParams,
  replaceSearchParams,
  withSearchParams,
} from '@/shared/lib/search-param';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { isUuid } from '@/shared/lib/uuid';
import { InPageLink } from '@/shared/ui/action/InPageLink';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { Melos } from '@/shared/ui/brand/Melos';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { nearest } from '../model/nearest';
import { readSideTab } from '../model/side-tab';
import { useOpenedPosts, type OpenedPost } from '../model/use-opened-posts';
import { NewPostButton } from './NewPostButton';
import { DeletedPost } from './DeletedPost';
import { PostEditor } from './PostEditor';
import { PostList } from './PostList';
import { PostFrame } from './PostFrame';
import { PostReader } from './PostReader';
import { PostsEmpty } from './PostsEmpty';
import { PostSkeleton } from './PostSkeleton';
import styles from './write.module.css';

export function WriteView({
  organizationId,
  me,
  filters,
  alone,
  today,
  first,
  opened: firstOpened,
  welcome,
}: {
  organizationId: string;
  me: Person;
  filters: PostFilters;
  alone: boolean;
  today: string;
  first: PostPage;
  opened: OpenedPost | null;
  welcome: string | null;
}) {
  const params = useSearchParams();
  const askedId = params.get('post');
  const asked = isUuid(askedId);
  const { openId, opened, load, start, change, rest } = useOpenedPosts(
    organizationId,
    asked ? askedId : null,
    firstOpened,
  );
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
    start(post);
    pushSearchParams({ post: post.id, tab: 'details', welcome: null });
  }

  function showChange(post: Post) {
    change(post);
    update((rows) => rows.map((row) => (row.id === post.id ? post : row)));
  }

  function leaveDeleted(postId: string) {
    const rows = [
      ...(columns.current?.querySelectorAll<HTMLElement>('[data-post]') ?? []),
    ].map((row) => row.dataset.post ?? null);
    const at = rows.indexOf(postId);
    focusNext.current = rows[at + 1] ?? rows[at - 1] ?? null;
    const left = items.filter(({ id }) => id !== postId);
    update(() => left);
    rest(filters.days ? nearest(left, today) : null);
    replaceSearchParams({ post: null });
  }

  function openPost({ post, comments, history }: OpenedPost) {
    const tab = readSideTab(params.get('tab') ?? undefined, post, me.id);
    const shared = {
      organizationId,
      me,
      today,
      tab,
      comments,
      onChanged: showChange,
    };
    if (post.person.id !== me.id)
      return <PostReader key={post.id} {...shared} post={post} />;
    if (post.deleted_at)
      return (
        <DeletedPost
          key={post.id}
          organizationId={organizationId}
          post={post}
          onChanged={change}
        />
      );
    return (
      <PostEditor
        key={post.id}
        {...shared}
        first={post}
        started={post.id === startedId}
        history={history}
        onDeleted={() => leaveDeleted(post.id)}
      />
    );
  }

  function pane() {
    if (typeof opened === 'object') return openPost(opened);
    if (openId && !opened) return <PostSkeleton />;
    return (
      <PostFrame>
        {welcome !== null && <Melos act="cheer" text={welcome} />}
        {openId && opened === 'gone' && (
          <EmptyState
            title="This post isn’t here"
            description="The person who wrote it may have deleted it."
          />
        )}
        {openId && opened === 'failed' && (
          <EmptyState
            title="Unable to load this post"
            action={
              <PanelButton onClick={() => void load(openId)}>
                Try again
              </PanelButton>
            }
          />
        )}
        {!openId &&
          (items.length > 0 ? (
            <EmptyState
              title="No post open"
              description="Pick one from the list, or start a new one."
            />
          ) : (
            <PostsEmpty filters={filters} />
          ))}
      </PostFrame>
    );
  }

  return (
    <>
      <SiteHeader
        title="Write"
        back={
          asked && (
            <InPageLink
              className={styles.back}
              href={list}
              aria-label="Back to posts"
              data-hint="Back to posts"
            >
              <ChevronLeft aria-hidden="true" />
            </InPageLink>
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
          data-open={openId !== null || undefined}
          data-asked={asked || undefined}
          data-welcome={welcome !== null || undefined}
        >
          <PostList
            personId={me.id}
            filters={filters}
            alone={alone}
            today={today}
            openId={openId}
            posts={items}
            more={cursor !== null}
            pending={pending}
            error={error}
            onMore={() => void loadMore()}
            onIntent={(postId) => void load(postId)}
          />
          <section className={styles.pane} aria-label="Post">
            {pane()}
          </section>
        </div>
      </PageBody>
    </>
  );
}
