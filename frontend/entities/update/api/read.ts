import 'server-only';

import { isApiError } from '@/shared/api/api-error';
import { fetchAsPerson } from '@/shared/session';
import type { UpdateFilters } from '../model/filters';
import type { Update, UpdatePage } from '../model/types';
import { updatePath, updatesPath } from './path';

export function readUpdates(
  organizationId: string,
  filters: UpdateFilters,
): Promise<UpdatePage> {
  return fetchAsPerson(updatesPath(organizationId, filters));
}

export async function readUpdate(
  organizationId: string,
  updateId: string,
): Promise<Update | null> {
  try {
    return await fetchAsPerson<Update>(updatePath(organizationId, updateId));
  } catch (error) {
    if (isApiError(error) && error.status === 404) return null;
    throw error;
  }
}
