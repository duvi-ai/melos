import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { InvitePage } from '../model/types';
import { invitesPath } from './path';

export function readInvites(organizationId: string): Promise<InvitePage> {
  return fetchAsPerson(invitesPath(organizationId));
}
