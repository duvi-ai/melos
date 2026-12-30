import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { BellPage } from '../model/types';
import { bellPagePath } from './path';

export function readBell(organizationId: string): Promise<BellPage> {
  return fetchAsPerson(bellPagePath(organizationId));
}
