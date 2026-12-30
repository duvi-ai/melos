import { readFeatures } from '@/entities/feature/server';
import { readMembers } from '@/entities/member/server';
import { readCurrent } from '@/entities/session/server';
import { readUpdateFilters } from '@/entities/update';
import { readUpdateMap, readUpdates } from '@/entities/update/server';
import { mcpUrl } from '@/shared/config/env';
import { todayKey } from '@/shared/lib/date-range';
import { isUuid } from '@/shared/lib/uuid';
import { UpdatesView } from '@/views/updates';

export default async function UpdatesPage({
  searchParams,
}: PageProps<'/updates'>) {
  const [params, current] = await Promise.all([searchParams, readCurrent()]);
  if (!current?.organization) return null;

  const { me, organization } = current;
  const filters = readUpdateFilters(params, organization.time_zone);
  const [first, features, members, opened] = await Promise.all([
    readUpdates(organization.id, filters),
    readFeatures(organization.id),
    readMembers(organization.id, null),
    isUuid(params.open) ? readUpdateMap(organization.id, params.open) : null,
  ]);

  return (
    <UpdatesView
      key={organization.id}
      organizationId={organization.id}
      personId={me.id}
      mcpUrl={mcpUrl()}
      today={todayKey(me.time_zone)}
      filters={filters}
      first={first}
      features={features}
      members={members}
      opened={opened}
    />
  );
}
