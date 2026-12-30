import 'server-only';

import { cursorQuery } from '@/shared/api/cursor';
import { isSuccessEnvelope } from '@/shared/api/envelope';
import { callBackend } from '@/shared/api/upstream';
import { readSession } from '@/shared/session';
import type { FeatureList, UpdateItem, UpdatePage } from '../model/types';

export async function readUpdates(
  organizationId: string,
  options: {
    query?: string;
    featureId?: string;
    userId?: string;
    fromDay?: string | null;
    limit?: number;
  } = {},
): Promise<UpdatePage> {
  const session = await readSession();
  if (!session) {
    return { updates: [], has_more: false, next_offset_id: null };
  }
  const search = cursorQuery({
    limit: options.limit ?? 25,
    params: {
      query: options.query || undefined,
      feature_id: options.featureId || undefined,
      user_id: options.userId || undefined,
      from: options.fromDay || undefined,
    },
  });
  const response = await callBackend(
    `/organizations/${encodeURIComponent(organizationId)}/updates${search}`,
    { token: session.token },
  );
  if (!response.ok) {
    return { updates: [], has_more: false, next_offset_id: null };
  }
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<UpdatePage>(body)) {
    return { updates: [], has_more: false, next_offset_id: null };
  }
  return body.data;
}

export async function readUpdate(
  organizationId: string,
  updateId: string,
): Promise<UpdateItem | null> {
  const session = await readSession();
  if (!session) return null;
  const response = await callBackend(
    `/organizations/${encodeURIComponent(organizationId)}/updates/${encodeURIComponent(updateId)}`,
    { token: session.token },
  );
  if (!response.ok) return null;
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<UpdateItem>(body)) return null;
  return body.data;
}

export async function readFeatures(
  organizationId: string,
): Promise<FeatureList> {
  const session = await readSession();
  if (!session) return { features: [] };
  const response = await callBackend(
    `/organizations/${encodeURIComponent(organizationId)}/features`,
    { token: session.token },
  );
  if (!response.ok) return { features: [] };
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<FeatureList>(body)) return { features: [] };
  return body.data;
}
