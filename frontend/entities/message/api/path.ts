import { cursorQuery } from '@/shared/api/cursor';

const PAGE_SIZE = 25;

export function messagesPath(organizationId: string): string {
  return `/organizations/${organizationId}/messages`;
}

export function messagePagePath(
  organizationId: string,
  cursor?: string,
): string {
  return `${messagesPath(organizationId)}${cursorQuery({ limit: PAGE_SIZE, cursor })}`;
}

export function undoPath(organizationId: string, actionId: string): string {
  return `/organizations/${organizationId}/actions/${actionId}/undo`;
}
