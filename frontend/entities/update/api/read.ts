import 'server-only';

import { isApiError } from '@/shared/api/api-error';
import { cursorQuery } from '@/shared/api/cursor';
import { fetchAsPerson } from '@/shared/session';
import type { FeatureList, UpdateItem, UpdatePage } from '../model/types';

export function readUpdates(
  organizationId: string,
  options: {
    query?: string;
    featureId?: string;
    userId?: string;
    fromDay?: string | null;
    limit?: number;
  } = {},
): Promise<UpdatePage> {
  const search = cursorQuery({
    limit: options.limit ?? 25,
    params: {
      query: options.query || undefined,
      feature_id: options.featureId || undefined,
      user_id: options.userId || undefined,
      from: options.fromDay || undefined,
    },
  });
  return fetchAsPerson(
    `/organizations/${encodeURIComponent(organizationId)}/updates${search}`,
  );
}

export async function readUpdate(
  organizationId: string,
  updateId: string,
): Promise<UpdateItem | null> {
  try {
    return await fetchAsPerson<UpdateItem>(
      `/organizations/${encodeURIComponent(organizationId)}/updates/${encodeURIComponent(updateId)}`,
    );
  } catch (error) {
    if (isApiError(error) && error.status === 404) return null;
    throw error;
  }
}

export function readFeatures(organizationId: string): Promise<FeatureList> {
  return fetchAsPerson(
    `/organizations/${encodeURIComponent(organizationId)}/features`,
  );
}
