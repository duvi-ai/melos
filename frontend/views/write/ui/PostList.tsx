'use client';

import { ChevronLeft } from 'lucide-react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTransition } from 'react';

import type { PostFilters, PostRow } from '@/entities/post';
import { withSearchParams, type SearchChange } from '@/shared/lib/search-param';
import { Segmented } from '@/shared/ui/action/Segmented';
import { ListMore } from '@/shared/ui/data/ListMore';
import { SearchField } from '@/shared/ui/data/SearchField';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { byWeek } from '../model/by-week';
import { PostRowLink } from './PostRowLink';
import styles from './write.module.css';

const SHOW_TITLES = { all: 'All posts', deleted: 'Deleted' };

function PostsEmpty({ filters }: { filters: PostFilters }) {
  if (filters.query)
    return (
      <EmptyState
        compact
        title="No posts found"
        description="Try other words."
      />
    );
  if (filters.show === 'deleted')
    return <EmptyState compact title="Nothing deleted" />;
  return (
    <EmptyState
      compact
      title={filters.show ? 'No posts yet' : 'Nothing planned'}
      description="A new post starts with today as its day."
    />
  );
}

export function PostList({
  personId,
  filters,
  alone,
  today,
  openId,
  posts,
  more,
  pending,
  error,
  onMore,
}: {
  personId: string;
  filters: PostFilters;
  alone: boolean;
  today: string;
  openId: string | null;
  posts: PostRow[];
  more: boolean;
  pending: boolean;
  error: string | null;
  onMore: () => void;
}) {
  const router = useRouter();
  const params = useSearchParams();
  const [switching, start] = useTransition();
  const everyone = filters.personId === null;

  const to = (change: SearchChange) =>
    withSearchParams(`/write?${params.toString()}`, {
      welcome: null,
      ...change,
    });

  const row = (post: PostRow, inWeek: boolean) => (
    <PostRowLink
      key={post.id}
      post={post}
      author={
        everyone
          ? post.person.id === personId
            ? 'You'
            : post.person.name
          : null
      }
      today={today}
      inWeek={inWeek}
      open={post.id === openId}
      href={to({ post: post.id })}
    />
  );

  return (
    <section className={styles.list} aria-label="Posts">
      {filters.show && (
        <Link
          className={styles.showing}
          href={to({ show: null, post: null })}
          scroll={false}
        >
          <ChevronLeft aria-hidden="true" />
          {SHOW_TITLES[filters.show]}
        </Link>
      )}
      <div className={styles.filters}>
        {!alone && filters.show !== 'deleted' && (
          <Segmented
            label="Whose posts"
            value={everyone ? 'everyone' : 'yours'}
            options={[
              { value: 'yours', label: 'Yours' },
              { value: 'everyone', label: 'Everyone' },
            ]}
            pending={switching}
            onChange={(who) =>
              start(() =>
                router.replace(
                  to({ who: who === 'yours' ? null : who, post: null }),
                  { scroll: false },
                ),
              )
            }
          />
        )}
        <SearchField label="Search posts" />
      </div>
      {posts.length === 0 && <PostsEmpty filters={filters} />}
      {filters.days
        ? byWeek(posts, today).map((week) => (
            <section key={week.start}>
              <h2 className={styles.week}>{week.label}</h2>
              {week.posts.map((post) => row(post, true))}
            </section>
          ))
        : posts.map((post) => row(post, false))}
      <ListMore more={more} pending={pending} error={error} onMore={onMore} />
      {filters.days && (
        <nav className={styles.more} aria-label="More posts">
          <Link href={to({ show: 'all', post: null })} scroll={false}>
            All posts
          </Link>
          {!everyone && (
            <Link href={to({ show: 'deleted', post: null })} scroll={false}>
              Deleted
            </Link>
          )}
        </nav>
      )}
    </section>
  );
}
