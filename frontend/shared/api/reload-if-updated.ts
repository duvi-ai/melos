'use client';

import { unstable_isUnrecognizedActionError } from 'next/navigation';

export function reloadIfUpdated(error: unknown): void {
  if (unstable_isUnrecognizedActionError(error)) window.location.reload();
}
