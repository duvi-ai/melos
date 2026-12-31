import { captureException, init } from '@sentry/nextjs';

import { sendReportsWith } from '@/shared/lib/report-error';
import { sentryOptions, type SentryTarget } from '@/shared/lib/sentry';

export function start(target: SentryTarget): void {
  init({ ...sentryOptions(target), tunnel: '/api/errors' });
  sendReportsWith(captureException);
}
