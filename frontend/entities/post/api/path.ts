import { cursorQuery } from '@/shared/api/cursor';
import type { PostFilters } from '../model/filters';

const PAGE_SIZE = 25;

export function postsBase(organizationId: string): string {
  return `/organizations/${organizationId}/posts`;
}

export function postsPath(
  organizationId: string,
  { query, personId, teamId, show, days }: PostFilters,
  cursor?: string,
): string {
  const search = cursorQuery({
    limit: PAGE_SIZE,
    cursor,
    params: {
      query: query ?? undefined,
      user_id: personId ?? undefined,
      team_id: teamId ?? undefined,
      state: show === 'deleted' ? show : undefined,
      from: days?.from,
      to: days?.to,
    },
  });
  return `${postsBase(organizationId)}${search}`;
}

export function historyPath(
  organizationId: string,
  postId: string,
  cursor?: string,
): string {
  return `${postPath(organizationId, postId)}/history${cursorQuery({ limit: PAGE_SIZE, cursor })}`;
}

export function postPath(organizationId: string, postId: string): string {
  return `${postsBase(organizationId)}/${postId}`;
}
