import { X } from 'lucide-react';

import type { Feature } from '@/entities/feature';
import type { MemberPage } from '@/entities/member';
import type { UpdateFilters, UpdatePage } from '@/entities/update';
import { DATE_RANGE_PRESET_LABELS } from '@/shared/lib/date-range';
import type { SearchChange } from '@/shared/lib/search-param';
import styles from './updates.module.css';

function personLabel(
  id: string,
  personId: string,
  { members }: MemberPage,
  { updates }: UpdatePage,
): string {
  if (id === personId) return 'You';
  return (
    members.find(({ user_id }) => user_id === id)?.name ??
    updates.find(({ person }) => person.id === id)?.person.name ??
    'One person'
  );
}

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
      label: personLabel(filters.personId, personId, members, first),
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
      {active.map(({ name, label }) => (
        <button
          key={name}
          type="button"
          className={styles.tag}
          aria-label={`Remove filter ${label}`}
          onClick={() => onChange({ [name]: null })}
        >
          <span className={styles.tagLabel}>{label}</span>
          <X aria-hidden="true" />
        </button>
      ))}
    </div>
  );
}
