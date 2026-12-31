'use client';

import type { Feature } from '@/entities/feature';
import { usePeopleGroup, type MemberPage } from '@/entities/member';
import { UPDATE_DAYS, type UpdateFilters } from '@/entities/update';
import { DATE_RANGE_PRESET_LABELS } from '@/shared/lib/date-range';
import type { SearchChange } from '@/shared/lib/search-param';
import { FilterMenu } from '@/shared/ui/action/FilterMenu';
import { useNamedOptions } from '@/shared/ui/action/use-named-options';
import { SearchField } from '@/shared/ui/data/SearchField';

export function UpdateTools({
  organizationId,
  personId,
  filters,
  features,
  members,
  onChange,
}: {
  organizationId: string;
  personId: string;
  filters: UpdateFilters;
  features: Feature[];
  members: MemberPage;
  onChange: (change: SearchChange) => void;
}) {
  const people = usePeopleGroup(organizationId, personId, members);
  const named = useNamedOptions(features, {
    all: 'All features',
    find: 'Find a feature',
  });

  return (
    <>
      <SearchField label="Search updates" place="header" />
      <FilterMenu
        active={Boolean(filters.personId || filters.featureId || filters.days)}
        groups={[
          {
            label: 'Person',
            value: filters.personId ?? '',
            ...people,
            onPick: (value) => onChange({ person: value || null }),
          },
          {
            label: 'Day',
            value: filters.days ?? '',
            options: [
              { value: '', label: 'Any day' },
              ...UPDATE_DAYS.map((days) => ({
                value: days,
                label: DATE_RANGE_PRESET_LABELS[days],
              })),
            ],
            onPick: (value) => onChange({ days: value || null }),
          },
          {
            label: 'Feature',
            value: filters.featureId ?? '',
            ...named,
            onPick: (value) => onChange({ feature: value || null }),
          },
        ]}
      />
    </>
  );
}
