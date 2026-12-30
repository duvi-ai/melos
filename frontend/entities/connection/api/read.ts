import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { Connection } from '../model/types';

export async function readConnections(
  organizationId: string,
): Promise<Connection[]> {
  const { connections } = await fetchAsPerson<{ connections: Connection[] }>(
    `/organizations/${organizationId}/connections`,
  );
  return connections;
}
