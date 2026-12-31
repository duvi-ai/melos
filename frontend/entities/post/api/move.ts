import { apiFetch } from '@/shared/api/browser';
import type { Post } from '../model/types';
import { postPath } from './path';

export function movePost(
  organizationId: string,
  postId: string,
  day: string,
): Promise<Post> {
  return apiFetch<Post>(postPath(organizationId, postId), {
    method: 'PATCH',
    body: JSON.stringify({ day }),
  });
}
