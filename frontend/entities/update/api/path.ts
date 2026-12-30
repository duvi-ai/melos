import { cursorQuery } from '@/shared/api/cursor';
import type { UpdateFilters } from '../model/filters';

const PAGE_SIZE = 25;

export function updatesPath(
  organizationId: string,
  { query, featureId, personId, from }: UpdateFilters,
  cursor?: string,
): string {
  const search = cursorQuery({
    limit: PAGE_SIZE,
    cursor,
    params: {
      query: query ?? undefined,
      feature_id: featureId ?? undefined,
      user_id: personId ?? undefined,
      from: from ?? undefined,
    },
  });
  return `/organizations/${organizationId}/updates${search}`;
}

export function updatePath(organizationId: string, updateId: string): string {
  return `/organizations/${organizationId}/updates/${updateId}`;
}

export function updateMapPath(
  organizationId: string,
  updateId: string,
): string {
  return `${updatePath(organizationId, updateId)}/close`;
}
