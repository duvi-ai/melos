import { cursorQuery } from '@/shared/api/cursor';

const PAGE_SIZE = 25;

function launchesBase(organizationId: string): string {
  return `/organizations/${organizationId}/launches`;
}

export function launchesPath(organizationId: string, cursor?: string): string {
  return `${launchesBase(organizationId)}${cursorQuery({ limit: PAGE_SIZE, cursor })}`;
}

export function launchPath(organizationId: string, launchId: string): string {
  return `${launchesBase(organizationId)}/${launchId}`;
}

export function partPath(
  organizationId: string,
  launchId: string,
  postId: string,
): string {
  return `${launchPath(organizationId, launchId)}/posts/${postId}`;
}
