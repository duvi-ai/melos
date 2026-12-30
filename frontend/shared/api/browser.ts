import { safeNext } from '../lib/safe-next';
import { ApiError } from './api-error';
import { isErrorEnvelope, isSuccessEnvelope } from './envelope';

function redirectToSignIn() {
  if (typeof window === 'undefined') return;
  if (window.location.pathname === '/sign-in') return;
  const next = safeNext(`${window.location.pathname}${window.location.search}`);
  window.location.assign(
    next ? `/sign-in?next=${encodeURIComponent(next)}` : '/sign-in',
  );
}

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
  if (response.status === 204) return undefined as T;

  const body: unknown = await response.json().catch(() => null);
  if (isErrorEnvelope(body)) {
    if (response.status === 401 || body.error.code === 'UNAUTHORIZED') {
      redirectToSignIn();
    }
    throw new ApiError(
      body.error.code,
      body.error.message,
      response.status,
      body.error.rid,
    );
  }
  if (!response.ok || !isSuccessEnvelope<T>(body)) {
    if (response.status === 401) redirectToSignIn();
    throw new ApiError(
      'UNEXPECTED_RESPONSE',
      'Unable to finish that. Try again.',
      response.status,
      '',
    );
  }
  return body.data;
}
