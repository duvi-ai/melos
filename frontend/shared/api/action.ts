import { ApiError, isApiError } from './api-error';

export type ActionResult<T> =
  { ok: true; data: T } | { ok: false; code: string; message: string };

export async function toResult<T>(
  call: () => Promise<T>,
  fallback: string,
): Promise<ActionResult<T>> {
  try {
    return { ok: true, data: await call() };
  } catch (error) {
    return isApiError(error)
      ? { ok: false, code: error.code, message: error.message }
      : { ok: false, code: 'UNEXPECTED_RESPONSE', message: fallback };
  }
}

export function unpack<T>(result: ActionResult<T>): T {
  if (result.ok) return result.data;
  throw new ApiError(result.code, result.message, 0, '');
}
