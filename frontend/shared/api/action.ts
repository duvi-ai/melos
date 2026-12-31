import { ApiError } from './api-error';

export type ActionResult<T> =
  { ok: true; data: T } | { ok: false; code: string; message: string };

export function unpack<T>(result: ActionResult<T>): T {
  if (result.ok) return result.data;
  throw new ApiError(result.code, result.message, 0, '');
}
