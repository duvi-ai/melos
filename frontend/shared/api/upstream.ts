import 'server-only';

import { backendUrl } from '@/shared/config/env';
import { readEnvelope } from './envelope';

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

export async function fetchBackend<T>(
  path: string,
  init?: RequestInit & { token?: string },
): Promise<T> {
  return readEnvelope<T>(await callBackend(path, init));
}
