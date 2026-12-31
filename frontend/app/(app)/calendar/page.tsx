import { readMembers } from '@/entities/member/server';
import { readPosts } from '@/entities/post/server';
import { readCurrent } from '@/entities/session/server';
import { readTeams } from '@/entities/team/server';
import { todayKey } from '@/shared/lib/date-range';
import { CalendarView, readWeekFilters } from '@/views/calendar';

export default async function CalendarPage({
  searchParams,
}: PageProps<'/calendar'>) {
  const [params, current] = await Promise.all([searchParams, readCurrent()]);
  if (!current?.organization) return null;

  const { me, organization } = current;
  const today = todayKey(me.time_zone);
  const filters = readWeekFilters(params, today);
  const [first, members, teams] = await Promise.all([
    readPosts(organization.id, filters),
    readMembers(organization.id, null),
    readTeams(organization.id),
  ]);

  return (
    <CalendarView
      key={organization.id}
      organizationId={organization.id}
      personId={me.id}
      today={today}
      filters={filters}
      first={first}
      members={members}
      teams={teams}
    />
  );
}
