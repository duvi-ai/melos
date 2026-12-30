import 'server-only';

import { ApiError } from '@/shared/api/api-error';
import { fetchBackend } from '@/shared/api/upstream';
import { readSession } from './session';

export async function fetchAsPerson<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const session = await readSession();
  if (!session) throw new ApiError('UNAUTHORIZED', 'Sign in again', 401, '');
  return fetchBackend<T>(path, { ...init, token: session.token });
}
