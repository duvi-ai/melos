import { apiFetch } from '@/shared/api/browser';
import type { Post } from '../model/types';
import { postsBase } from './path';

export function startPost(
  organizationId: string,
  { day, updateIds = [] }: { day: string; updateIds?: string[] },
): Promise<Post> {
  return apiFetch<Post>(postsBase(organizationId), {
    method: 'POST',
    body: JSON.stringify({ day, update_ids: updateIds }),
  });
}
