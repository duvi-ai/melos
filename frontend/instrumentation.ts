import { captureRequestError, init } from '@sentry/nextjs';

import { melosVersion, sentryDsn } from '@/shared/config/env';
import { withOriginalFrames } from '@/shared/lib/original-frames';
import { sentryOptions } from '@/shared/lib/sentry';

export function register() {
  const dsn = sentryDsn();
  if (!dsn) return;
  const options = sentryOptions({ dsn, version: melosVersion() });
  init({
    ...options,
    serverName: 'website',
    beforeSend: (event, hint) => {
      const kept = options.beforeSend(event, hint);
      return kept && withOriginalFrames(kept);
    },
  });
}

export const onRequestError = captureRequestError;
