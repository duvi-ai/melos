import { personLabel, type MemberPage } from '@/entities/member';
import type { PostRow } from '@/entities/post';
import type { Team } from '@/entities/team';
import type { SearchChange } from '@/shared/lib/search-param';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { FilterTags, type FilterTag } from '@/shared/ui/data/FilterTags';
import type { WeekFilters } from '../model/filters';
import styles from './calendar.module.css';

export function WeekBar({
  personId,
  filters,
  members,
  teams,
  posts,
  isCurrent,
  onToday,
  onChange,
}: {
  personId: string;
  filters: WeekFilters;
  members: MemberPage;
  teams: Team[];
  posts: PostRow[];
  isCurrent: boolean;
  onToday: () => void;
  onChange: (change: SearchChange) => void;
}) {
  const tags: FilterTag[] = [];
  if (filters.personId)
    tags.push({
      name: 'person',
      label: personLabel(filters.personId, personId, members, posts),
    });
  if (filters.teamId)
    tags.push({
      name: 'team',
      label: teams.find(({ id }) => id === filters.teamId)?.name ?? 'One team',
    });
  if (isCurrent && tags.length === 0) return null;

  return (
    <div className={styles.bar}>
      {!isCurrent && (
        <PanelButton size="small" onClick={onToday}>
          Today
        </PanelButton>
      )}
      <FilterTags tags={tags} onRemove={(name) => onChange({ [name]: null })} />
    </div>
  );
}
