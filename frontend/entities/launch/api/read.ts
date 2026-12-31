import 'server-only';

import { isApiError } from '@/shared/api/api-error';
import { fetchAsPerson } from '@/shared/session';
import type { Launch, LaunchPage } from '../model/types';
import { launchesPath, launchPath } from './path';

export function readLaunches(organizationId: string): Promise<LaunchPage> {
  return fetchAsPerson(launchesPath(organizationId));
}

export async function readLaunch(
  organizationId: string,
  launchId: string,
): Promise<Launch | null> {
  try {
    return await fetchAsPerson<Launch>(launchPath(organizationId, launchId));
  } catch (error) {
    if (isApiError(error) && error.status === 404) return null;
    throw error;
  }
}
