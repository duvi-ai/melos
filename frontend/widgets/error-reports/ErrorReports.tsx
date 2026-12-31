import { connection } from 'next/server';

import { melosVersion, sentryDsn } from '@/shared/config/env';
import { BrowserSentry } from './BrowserSentry';

export async function ErrorReports() {
  await connection();
  const dsn = sentryDsn();
  return dsn ? <BrowserSentry dsn={dsn} version={melosVersion()} /> : null;
}
