import { cursorQuery } from '@/shared/api/cursor';

const PAGE_SIZE = 25;

export function membersPath(
  organizationId: string,
  { query, cursor }: { query: string | null; cursor?: string },
): string {
  const search = cursorQuery({
    limit: PAGE_SIZE,
    cursor,
    params: { query: query ?? undefined },
  });
  return `/organizations/${organizationId}/members${search}`;
}
