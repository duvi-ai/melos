'use client';

import { useEffect, useState } from 'react';

import { membersPath, type MemberPage } from '@/entities/member';
import { postsPath, type PostPage } from '@/entities/post';
import { updatesPath, type UpdatePage } from '@/entities/update';
import { apiFetch } from '@/shared/api/browser';
import { readSearchText } from '@/shared/lib/search-text';
import {
  allItem,
  personItem,
  postItem,
  updateItem,
  type SearchGroup,
  type SearchItem,
} from './search-items';

const SETTLE_MS = 200;
const PER_GROUP = 5;

type Results = { query: string; groups: SearchGroup[]; failed: boolean };

const NO_RESULTS: Results = { query: '', groups: [], failed: false };

function shortened(items: SearchItem[], all: SearchItem): SearchItem[] {
  return items.length > PER_GROUP ? [...items.slice(0, PER_GROUP), all] : items;
}

async function searchAll(
  organizationId: string,
  personId: string,
  query: string,
  signal: AbortSignal,
): Promise<Results> {
  const [posts, updates, members] = await Promise.allSettled([
    apiFetch<PostPage>(
      postsPath(organizationId, {
        query,
        personId: null,
        teamId: null,
        show: null,
        days: null,
      }),
      { signal },
    ),
    apiFetch<UpdatePage>(
      updatesPath(organizationId, {
        query,
        featureId: null,
        personId: null,
        days: null,
        from: null,
      }),
      { signal },
    ),
    apiFetch<MemberPage>(membersPath(organizationId, { query }), { signal }),
  ]);

  const groups: SearchGroup[] = [
    {
      label: 'Posts',
      items:
        posts.status === 'fulfilled'
          ? shortened(
              posts.value.posts.map((post) => postItem(post, personId)),
              allItem('See all in Write', '/write?who=everyone', query),
            )
          : [],
    },
    {
      label: 'Updates',
      items:
        updates.status === 'fulfilled'
          ? shortened(
              updates.value.updates.map((update) =>
                updateItem(update, personId),
              ),
              allItem('See all in Updates', '/updates', query),
            )
          : [],
    },
    {
      label: 'People',
      items:
        members.status === 'fulfilled'
          ? shortened(
              members.value.members.map(personItem),
              allItem('See all in People', '/people', query),
            )
          : [],
    },
  ];

  return {
    query,
    groups: groups.filter(({ items }) => items.length > 0),
    failed: [posts, updates, members].some(
      ({ status }) => status === 'rejected',
    ),
  };
}

export function useSearchResults(
  organizationId: string,
  personId: string,
  text: string,
): { groups: SearchGroup[]; pending: boolean; failed: boolean } {
  const query = readSearchText(text);
  const [results, setResults] = useState(NO_RESULTS);

  useEffect(() => {
    if (!query) return;
    const stop = new AbortController();
    const timer = setTimeout(() => {
      void searchAll(organizationId, personId, query, stop.signal).then(
        (found) => {
          if (!stop.signal.aborted) setResults(found);
        },
      );
    }, SETTLE_MS);
    return () => {
      clearTimeout(timer);
      stop.abort();
    };
  }, [organizationId, personId, query]);

  if (!query) return { groups: [], pending: false, failed: false };
  const pending = results.query !== query;
  return {
    groups: results.groups,
    pending,
    failed: !pending && results.failed,
  };
}
