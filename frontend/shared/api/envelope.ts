export type SuccessEnvelope<T> = { data: T };

export type ErrorEnvelope = {
  error: { code: string; message: string; rid: string };
};

export function isErrorEnvelope(body: unknown): body is ErrorEnvelope {
  if (typeof body !== 'object' || body === null) return false;
  const error = (body as ErrorEnvelope).error;
  return (
    typeof error === 'object' &&
    error !== null &&
    typeof error.code === 'string' &&
    typeof error.message === 'string'
  );
}

export function isSuccessEnvelope<T>(
  body: unknown,
): body is SuccessEnvelope<T> {
  return typeof body === 'object' && body !== null && 'data' in body;
}
