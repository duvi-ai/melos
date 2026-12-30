import { cursorQuery } from '@/shared/api/cursor';

const PAGE_SIZE = 25;

export function bellPath(organizationId: string): string {
  return `/organizations/${organizationId}/bell`;
}

export function bellPagePath(organizationId: string, cursor?: string): string {
  return `${bellPath(organizationId)}${cursorQuery({ limit: PAGE_SIZE, cursor })}`;
}
