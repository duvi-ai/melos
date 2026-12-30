'use client';

import { useState } from 'react';

import type { Feature } from '@/entities/feature';
import type { MemberPage } from '@/entities/member';
import { UPDATE_DAYS, type UpdateFilters } from '@/entities/update';
import { DATE_RANGE_PRESET_LABELS } from '@/shared/lib/date-range';
import type { SearchChange } from '@/shared/lib/search-param';
import { FilterMenu } from '@/shared/ui/action/FilterMenu';
import { SearchField } from '@/shared/ui/data/SearchField';
import { usePeopleGroup } from '../model/use-people-group';

const FEW_FEATURES = 5;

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
  const [featureText, setFeatureText] = useState('');
  const wanted = featureText.trim().toLowerCase();
  const named = features
    .filter(({ name }) => name.toLowerCase().includes(wanted))
    .slice(0, FEW_FEATURES)
    .map(({ id, name }) => ({ value: id, label: name }));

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
            options: wanted
              ? named
              : [{ value: '', label: 'All features' }, ...named],
            find:
              features.length > FEW_FEATURES
                ? {
                    label: 'Find a feature',
                    text: featureText,
                    onChange: setFeatureText,
                  }
                : undefined,
            onPick: (value) => onChange({ feature: value || null }),
          },
        ]}
      />
    </>
  );
}
