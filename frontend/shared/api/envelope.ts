import { ApiError } from './api-error';

type SuccessEnvelope<T> = { data: T };

type ErrorEnvelope = {
  error: { code: string; message: string; rid: string };
};

function isErrorEnvelope(body: unknown): body is ErrorEnvelope {
  if (typeof body !== 'object' || body === null) return false;
  const error = (body as ErrorEnvelope).error;
  return (
    typeof error === 'object' &&
    error !== null &&
    typeof error.code === 'string' &&
    typeof error.message === 'string'
  );
}

function isSuccessEnvelope<T>(body: unknown): body is SuccessEnvelope<T> {
  return typeof body === 'object' && body !== null && 'data' in body;
}

export async function readEnvelope<T>(response: Response): Promise<T> {
  if (response.status === 204) return undefined as T;

  const body: unknown = await response.json().catch(() => null);
  if (isErrorEnvelope(body)) {
    throw new ApiError(
      body.error.code,
      body.error.message,
      response.status,
      body.error.rid,
    );
  }
  if (!response.ok || !isSuccessEnvelope<T>(body)) {
    throw new ApiError(
      'UNEXPECTED_RESPONSE',
      'Unable to finish that. Try again.',
      response.status,
      '',
    );
  }
  return body.data;
}
