import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { ThreadPage } from '../model/types';
import { commentPagePath } from './path';

export function readComments(
  organizationId: string,
  postId: string,
): Promise<ThreadPage> {
  return fetchAsPerson(commentPagePath(organizationId, postId));
}
