import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { MemberPage } from '../model/types';
import { membersPath } from './path';

export function readMembers(
  organizationId: string,
  query: string | null,
): Promise<MemberPage> {
  return fetchAsPerson(membersPath(organizationId, { query }));
}
