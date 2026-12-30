import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { MessagePage } from '../model/types';
import { messagePagePath } from './path';

export function readMessages(organizationId: string): Promise<MessagePage> {
  return fetchAsPerson(messagePagePath(organizationId));
}
