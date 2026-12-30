import { cursorQuery } from '@/shared/api/cursor';

const PAGE_SIZE = 25;

export function commentsPath(organizationId: string, postId: string): string {
  return `/organizations/${organizationId}/posts/${postId}/comments`;
}

export function commentPagePath(
  organizationId: string,
  postId: string,
  cursor?: string,
): string {
  return `${commentsPath(organizationId, postId)}${cursorQuery({ limit: PAGE_SIZE, cursor })}`;
}

export function commentPath(organizationId: string, commentId: string): string {
  return `/organizations/${organizationId}/comments/${commentId}`;
}
