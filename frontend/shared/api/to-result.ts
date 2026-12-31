import 'server-only';

import { captureException } from '@sentry/nextjs';

import type { ActionResult } from './action';
import { isApiError } from './api-error';

export async function toResult<T>(
  call: () => Promise<T>,
  fallback: string,
): Promise<ActionResult<T>> {
  try {
    return { ok: true, data: await call() };
  } catch (error) {
    if (isApiError(error))
      return { ok: false, code: error.code, message: error.message };
    captureException(error);
    return { ok: false, code: 'UNEXPECTED_RESPONSE', message: fallback };
  }
}
