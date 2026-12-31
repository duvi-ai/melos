import { readLaunch } from '@/entities/launch/server';
import { readMembers } from '@/entities/member/server';
import { runsLaunches } from '@/entities/session';
import { readCurrent } from '@/entities/session/server';
import { todayKey } from '@/shared/lib/date-range';
import { isUuid } from '@/shared/lib/uuid';
import { LaunchGone, LaunchView } from '@/views/launches';

export default async function LaunchPage({
  params,
}: PageProps<'/launches/[launchId]'>) {
  const [{ launchId }, current] = await Promise.all([params, readCurrent()]);
  if (!current?.organization) return null;

  const { me, organization } = current;
  const [launch, members] = await Promise.all([
    isUuid(launchId) ? readLaunch(organization.id, launchId) : null,
    readMembers(organization.id, null),
  ]);
  if (!launch) return <LaunchGone />;

  return (
    <LaunchView
      key={launch.id}
      organizationId={organization.id}
      personId={me.id}
      manages={runsLaunches(organization.role)}
      today={todayKey(me.time_zone)}
      launch={launch}
      members={members}
    />
  );
}
