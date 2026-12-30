import 'server-only';

import { isApiError } from '@/shared/api/api-error';
import { fetchAsPerson } from '@/shared/session';
import type { PostFilters } from '../model/filters';
import type { HistoryPage, Post, PostPage } from '../model/types';
import { historyPath, postPath, postsPath } from './path';

export function readPosts(
  organizationId: string,
  filters: PostFilters,
): Promise<PostPage> {
  return fetchAsPerson(postsPath(organizationId, filters));
}

export function readHistory(
  organizationId: string,
  postId: string,
): Promise<HistoryPage> {
  return fetchAsPerson(historyPath(organizationId, postId));
}

export async function readPost(
  organizationId: string,
  postId: string,
): Promise<Post | null> {
  try {
    return await fetchAsPerson<Post>(postPath(organizationId, postId));
  } catch (error) {
    if (isApiError(error) && error.status === 404) return null;
    throw error;
  }
}
