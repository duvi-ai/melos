import 'server-only';

import { isApiError } from '@/shared/api/api-error';
import { fetchAsPerson } from '@/shared/session';
import type { UpdateFilters } from '../model/filters';
import type { UpdateMap, UpdatePage } from '../model/types';
import { updateMapPath, updatesPath } from './path';

export function readUpdates(
  organizationId: string,
  filters: UpdateFilters,
): Promise<UpdatePage> {
  return fetchAsPerson(updatesPath(organizationId, filters));
}

export async function readUpdateMap(
  organizationId: string,
  updateId: string,
): Promise<UpdateMap | null> {
  try {
    return await fetchAsPerson<UpdateMap>(
      updateMapPath(organizationId, updateId),
    );
  } catch (error) {
    if (isApiError(error) && error.status === 404) return null;
    throw error;
  }
}
