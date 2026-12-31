'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { useTransition } from 'react';

import type { PostFilters, PostRow } from '@/entities/post';
import { withSearchParams, type SearchChange } from '@/shared/lib/search-param';
import { FilterMenu } from '@/shared/ui/action/FilterMenu';
import { FilterTags, type FilterTag } from '@/shared/ui/data/FilterTags';
import { ListMore } from '@/shared/ui/data/ListMore';
import { SearchField } from '@/shared/ui/data/SearchField';
import { byWeek } from '../model/by-week';
import { PostRowLink } from './PostRowLink';
import { PostsEmpty } from './PostsEmpty';
import styles from './write.module.css';

const SHOW_LABELS = { all: 'All posts', deleted: 'Deleted' };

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
  onIntent,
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
  onIntent: (postId: string) => void;
}) {
  const router = useRouter();
  const params = useSearchParams();
  const [filtering, startFiltering] = useTransition();
  const { show, personId: whose } = filters;
  const everyone = whose === null;

  const to = (change: SearchChange) =>
    withSearchParams(`/write?${params.toString()}`, {
      welcome: null,
      ...change,
    });

  function pick(change: SearchChange) {
    startFiltering(() =>
      router.replace(to({ post: null, ...change }), { scroll: false }),
    );
  }

  const tags: FilterTag[] = [
    ...(show ? [{ name: 'show', label: SHOW_LABELS[show] }] : []),
    ...(everyone ? [{ name: 'who', label: 'Everyone' }] : []),
  ];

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
      onIntent={() => onIntent(post.id)}
    />
  );

  return (
    <section className={styles.list} aria-label="Posts">
      <div className={styles.listHead}>
        <SearchField label="Search posts" place="header" />
        <FilterMenu
          active={tags.length > 0}
          groups={[
            {
              label: 'Show',
              value: show ?? '',
              options: [
                { value: '', label: 'Planned' },
                { value: 'all', label: SHOW_LABELS.all },
                { value: 'deleted', label: SHOW_LABELS.deleted },
              ],
              onPick: (value) =>
                pick({
                  show: value || null,
                  ...(value === 'deleted' && { who: null }),
                }),
            },
            ...(alone
              ? []
              : [
                  {
                    label: 'Whose',
                    value: everyone ? 'everyone' : '',
                    options: [
                      { value: '', label: 'Yours' },
                      { value: 'everyone', label: 'Everyone' },
                    ],
                    onPick: (value: string) =>
                      pick({
                        who: value || null,
                        ...(value && show === 'deleted' && { show: null }),
                      }),
                  },
                ]),
          ]}
        />
      </div>
      <div className={styles.rows} aria-busy={filtering || undefined}>
        {tags.length > 0 && (
          <div className={styles.tags}>
            <FilterTags
              tags={tags}
              onRemove={(name) => pick({ [name]: null })}
            />
          </div>
        )}
        {posts.length === 0 && (
          <div className={styles.none}>
            <PostsEmpty filters={filters} />
          </div>
        )}
        {filters.days
          ? byWeek(posts, today).map((week) => (
              <section key={week.start}>
                <h2 className={styles.week}>{week.label}</h2>
                {week.posts.map((post) => row(post, true))}
              </section>
            ))
          : posts.map((post) => row(post, false))}
        <ListMore more={more} pending={pending} error={error} onMore={onMore} />
      </div>
    </section>
  );
}
