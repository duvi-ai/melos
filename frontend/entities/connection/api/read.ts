import 'server-only';

import { isSuccessEnvelope } from '@/shared/api/envelope';
import { callBackend } from '@/shared/api/upstream';
import { readSession } from '@/shared/session';
import type { ConnectionList } from '../model/types';

export async function readConnections(
  organizationId: string,
): Promise<ConnectionList> {
  const session = await readSession();
  if (!session) return { connections: [] };
  const response = await callBackend(
    `/organizations/${encodeURIComponent(organizationId)}/connections`,
    { token: session.token },
  );
  if (!response.ok) return { connections: [] };
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<ConnectionList>(body)) return { connections: [] };
  return body.data;
}
