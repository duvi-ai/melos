import { readMembers } from '@/entities/member/server';
import { readCurrent } from '@/entities/session/server';
import type { DaysFilter, UpdateFilters } from '@/entities/update';
import {
  readFeatures,
  readUpdate,
  readUpdates,
} from '@/entities/update/server';
import { todayKey } from '@/shared/lib/date-range';
import { SEARCH_PARAM, readSearchText } from '@/shared/lib/search-text';
import { UpdatesView } from '@/views/updates';

function one(value: string | string[] | undefined): string {
  return typeof value === 'string' ? value.trim() : '';
}

function parseDays(value: string): DaysFilter {
  if (value === '7' || value === '30' || value === '90') return value;
  return 'all';
}

function fromDayFor(days: DaysFilter, timeZone: string): string | null {
  if (days === 'all') return null;
  const today = todayKey(timeZone);
  const startMs = Date.parse(`${today}T00:00:00.000Z`);
  const offset = (Number(days) - 1) * 86_400_000;
  return new Date(startMs - offset).toISOString().slice(0, 10);
}

export default async function UpdatesPage({
  searchParams,
}: PageProps<'/updates'>) {
  const [params, current] = await Promise.all([searchParams, readCurrent()]);
  if (!current?.organization) return null;

  const { me, organization } = current;
  const query = readSearchText(params[SEARCH_PARAM]) ?? '';
  const featureId = one(params.feature);
  const userId = one(params.person);
  const days = parseDays(one(params.days));
  const openId = one(params.open) || null;
  const fromDay = fromDayFor(days, organization.time_zone);

  const filters: UpdateFilters = { query, featureId, userId, days, fromDay };

  const [firstPage, featureList, memberPage, initialOpenUpdate] =
    await Promise.all([
      readUpdates(organization.id, {
        query,
        featureId,
        userId,
        fromDay,
        limit: 25,
      }),
      readFeatures(organization.id),
      readMembers(organization.id, null),
      openId ? readUpdate(organization.id, openId) : Promise.resolve(null),
    ]);

  return (
    <UpdatesView
      key={organization.id}
      organizationId={organization.id}
      currentUserId={me.id}
      firstPage={firstPage}
      features={featureList.features}
      members={memberPage.members}
      filters={filters}
      initialOpenUpdate={initialOpenUpdate}
      openId={openId}
    />
  );
}
