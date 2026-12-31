import { readInvites } from '@/entities/invite/server';
import { readMembers } from '@/entities/member/server';
import { isAdminRole } from '@/entities/session';
import { readCurrent } from '@/entities/session/server';
import { readTeams } from '@/entities/team/server';
import { readSearchText } from '@/shared/lib/search-text';
import { PeopleView } from '@/views/people';

export default async function PeoplePage({
  searchParams,
}: PageProps<'/people'>) {
  const [params, current] = await Promise.all([searchParams, readCurrent()]);
  if (!current?.organization) return null;

  const { me, organization } = current;
  const manages = isAdminRole(organization.role);
  const query = readSearchText(params.q);
  const [members, teams, invites] = await Promise.all([
    readMembers(organization.id, query),
    readTeams(organization.id),
    manages ? readInvites(organization.id) : null,
  ]);

  return (
    <PeopleView
      key={organization.id}
      organization={organization}
      personId={me.id}
      members={members}
      teams={teams}
      invites={invites}
      query={query}
    />
  );
}
