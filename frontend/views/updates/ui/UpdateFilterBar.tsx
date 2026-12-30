'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { useTransition } from 'react';

import type { Feature } from '@/entities/feature';
import type { MemberPage } from '@/entities/member';
import { UPDATE_DAYS, type UpdateFilters } from '@/entities/update';
import { DATE_RANGE_PRESET_SHORT_LABELS } from '@/shared/lib/date-range';
import { withSearchParams } from '@/shared/lib/search-param';
import { SearchField } from '@/shared/ui/data/SearchField';
import { FilterSelect } from '@/shared/ui/field/FilterSelect';
import styles from './updates.module.css';

export function UpdateFilterBar({
  personId,
  filters,
  features,
  members,
}: {
  personId: string;
  filters: UpdateFilters;
  features: Feature[];
  members: MemberPage;
}) {
  const router = useRouter();
  const params = useSearchParams();
  const [pending, start] = useTransition();
  const others = members.members.filter(({ user_id }) => user_id !== personId);

  function pick(name: 'feature' | 'person' | 'days', value: string) {
    const href = withSearchParams(`/updates?${params.toString()}`, {
      [name]: value || null,
    });
    start(() => router.replace(href, { scroll: false }));
  }

  return (
    <div className={styles.filters} aria-busy={pending || undefined}>
      <SearchField label="Search updates" />
      <div className={styles.menus}>
        {(features.length > 1 || filters.featureId) && (
          <FilterSelect
            boxed
            aria-label="Feature"
            value={filters.featureId ?? ''}
            onChange={(event) => pick('feature', event.target.value)}
          >
            <option value="">All features</option>
            {features.map(({ id, name }) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </FilterSelect>
        )}
        {others.length > 0 && !members.has_more && (
          <FilterSelect
            boxed
            aria-label="Person"
            value={filters.personId ?? ''}
            onChange={(event) => pick('person', event.target.value)}
          >
            <option value="">Everyone</option>
            <option value={personId}>You</option>
            {others.map(({ user_id, name }) => (
              <option key={user_id} value={user_id}>
                {name}
              </option>
            ))}
          </FilterSelect>
        )}
        <FilterSelect
          boxed
          aria-label="Days"
          value={filters.days ?? ''}
          onChange={(event) => pick('days', event.target.value)}
        >
          <option value="">Any day</option>
          {UPDATE_DAYS.map((days) => (
            <option key={days} value={days}>
              {DATE_RANGE_PRESET_SHORT_LABELS[days]}
            </option>
          ))}
        </FilterSelect>
      </div>
    </div>
  );
}
