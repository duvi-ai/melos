import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { Team } from '../model/types';

export async function readTeams(organizationId: string): Promise<Team[]> {
  const { teams } = await fetchAsPerson<{ teams: Team[] }>(
    `/organizations/${organizationId}/teams`,
  );
  return teams;
}
