import { isAdminRole } from '@/entities/session';
import {
  pickCurrentOrg,
  readCurrentOrgId,
  readInvites,
  readMe,
  readMembers,
  readTeams,
} from '@/entities/session/server';
import { SessionExpired } from '@/features/auth';
import { readSearchText } from '@/shared/lib/search-text';
import { PeopleView } from '@/views/people';

export const dynamic = 'force-dynamic';

export type PeopleTab = 'members' | 'invites' | 'teams';

function parseTab(
  raw: string | undefined,
  canManage: boolean,
  hasTeams: boolean,
): PeopleTab {
  if (raw === 'invites' && canManage) return 'invites';
  if (raw === 'teams' && (canManage || hasTeams)) return 'teams';
  return 'members';
}

export default async function PeoplePage({
  searchParams,
}: {
  searchParams: Promise<{
    q?: string | string[];
    tab?: string | string[];
  }>;
}) {
  const me = await readMe();
  if (!me) return <SessionExpired />;

  const currentOrg = pickCurrentOrg(me.organizations, await readCurrentOrgId());
  if (!currentOrg) return null;

  const params = await searchParams;
  const rawQuery = Array.isArray(params.q) ? params.q[0] : params.q;
  const rawTab = Array.isArray(params.tab) ? params.tab[0] : params.tab;
  const query = readSearchText(rawQuery) ?? '';
  const canManage = isAdminRole(currentOrg.role);

  const [firstMembers, teamList, inviteList] = await Promise.all([
    readMembers(currentOrg.id, { query: query || undefined, limit: 25 }),
    readTeams(currentOrg.id),
    canManage ? readInvites(currentOrg.id) : Promise.resolve({ invites: [] }),
  ]);

  const activeTab = parseTab(rawTab, canManage, teamList.teams.length > 0);

  return (
    <PeopleView
      key={`${currentOrg.id}:${query}`}
      organizationId={currentOrg.id}
      currentUserId={me.id}
      currentRole={currentOrg.role}
      activeTab={activeTab}
      firstMembers={firstMembers}
      teams={teamList.teams}
      invites={inviteList.invites}
      searchQuery={query}
    />
  );
}
