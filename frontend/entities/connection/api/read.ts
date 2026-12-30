import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { ConnectionList } from '../model/types';

export function readConnections(
  organizationId: string,
): Promise<ConnectionList> {
  return fetchAsPerson(
    `/organizations/${encodeURIComponent(organizationId)}/connections`,
  );
}
