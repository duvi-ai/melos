import { readLaunches } from '@/entities/launch/server';
import { runsLaunches } from '@/entities/session';
import { readCurrent } from '@/entities/session/server';
import { todayKey } from '@/shared/lib/date-range';
import { LaunchesView } from '@/views/launches';

export default async function LaunchesPage() {
  const current = await readCurrent();
  if (!current?.organization) return null;

  const { me, organization } = current;
  return (
    <LaunchesView
      key={organization.id}
      organizationId={organization.id}
      manages={runsLaunches(organization.role)}
      today={todayKey(me.time_zone)}
      first={await readLaunches(organization.id)}
    />
  );
}
