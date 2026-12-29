import 'server-only';

import { backendUrl } from '@/shared/config/env';

export async function callBackend(
  path: string,
  init: RequestInit & { token?: string } = {},
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (init.token) headers.set('authorization', `Bearer ${init.token}`);
  return fetch(`${backendUrl()}${path}`, {
    ...init,
    headers,
    cache: 'no-store',
  });
}
