import { cursorQuery } from '@/shared/api/cursor';

const PAGE_SIZE = 25;

export function invitesPath(organizationId: string, cursor?: string): string {
  const search = cursorQuery({ limit: PAGE_SIZE, cursor });
  return `/organizations/${organizationId}/invites${search}`;
}
