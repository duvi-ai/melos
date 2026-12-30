import { cursorQuery } from '@/shared/api/cursor';
import type { PostFilters } from '../model/filters';

const PAGE_SIZE = 25;

export function postsPath(
  organizationId: string,
  { query, personId, show, days }: PostFilters,
  cursor?: string,
): string {
  const search = cursorQuery({
    limit: PAGE_SIZE,
    cursor,
    params: {
      query: query ?? undefined,
      user_id: personId ?? undefined,
      state: show === 'deleted' ? show : undefined,
      from: days?.from,
      to: days?.to,
    },
  });
  return `/organizations/${organizationId}/posts${search}`;
}

export function historyPath(
  organizationId: string,
  postId: string,
  cursor?: string,
): string {
  return `${postPath(organizationId, postId)}/history${cursorQuery({ limit: PAGE_SIZE, cursor })}`;
}

export function postPath(organizationId: string, postId: string): string {
  return `/organizations/${organizationId}/posts/${postId}`;
}
