import { readEnvelope } from './envelope';

export function backendPath(path: string): string {
  return `/api/backend${path}`;
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const isForm = init.body instanceof FormData;
  const response = await fetch(backendPath(path), {
    ...init,
    headers: isForm
      ? init.headers
      : { 'content-type': 'application/json', ...init.headers },
  });
  if (response.status === 401) window.location.reload();
  return readEnvelope<T>(response);
}
