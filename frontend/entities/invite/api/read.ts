import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { Invite } from '../model/types';

export async function readInvites(organizationId: string): Promise<Invite[]> {
  const { invites } = await fetchAsPerson<{ invites: Invite[] }>(
    `/organizations/${organizationId}/invites`,
  );
  return invites;
}
