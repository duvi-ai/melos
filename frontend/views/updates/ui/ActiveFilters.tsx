import type { Feature } from '@/entities/feature';
import { personLabel, type MemberPage } from '@/entities/member';
import type { UpdateFilters, UpdatePage } from '@/entities/update';
import { DATE_RANGE_PRESET_LABELS } from '@/shared/lib/date-range';
import type { SearchChange } from '@/shared/lib/search-param';
import { FilterTags } from '@/shared/ui/data/FilterTags';
import styles from './updates.module.css';

export function ActiveFilters({
  personId,
  filters,
  features,
  members,
  first,
  onChange,
}: {
  personId: string;
  filters: UpdateFilters;
  features: Feature[];
  members: MemberPage;
  first: UpdatePage;
  onChange: (change: SearchChange) => void;
}) {
  const active = [
    filters.personId && {
      name: 'person',
      label: personLabel(filters.personId, personId, members, first.updates),
    },
    filters.days && {
      name: 'days',
      label: DATE_RANGE_PRESET_LABELS[filters.days],
    },
    filters.featureId && {
      name: 'feature',
      label:
        features.find(({ id }) => id === filters.featureId)?.name ??
        'One feature',
    },
  ].filter((filter) => filter !== null && filter !== '');

  if (active.length === 0) return null;

  return (
    <div className={styles.tags}>
      <FilterTags
        tags={active}
        onRemove={(name) => onChange({ [name]: null })}
      />
    </div>
  );
}
