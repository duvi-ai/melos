'use client';

import { useEffect } from 'react';

import type { SentryTarget } from '@/shared/lib/sentry';

export function BrowserSentry({ dsn, version }: SentryTarget) {
  useEffect(() => {
    void import('./start').then(({ start }) => start({ dsn, version }));
  }, [dsn, version]);
  return null;
}
