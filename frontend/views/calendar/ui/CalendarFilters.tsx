'use client';

import { usePeopleGroup, type MemberPage } from '@/entities/member';
import type { Team } from '@/entities/team';
import type { SearchChange } from '@/shared/lib/search-param';
import { FilterMenu } from '@/shared/ui/action/FilterMenu';
import { useNamedOptions } from '@/shared/ui/action/use-named-options';
import type { WeekFilters } from '../model/filters';

export function CalendarFilters({
  organizationId,
  personId,
  filters,
  members,
  teams,
  onChange,
}: {
  organizationId: string;
  personId: string;
  filters: WeekFilters;
  members: MemberPage;
  teams: Team[];
  onChange: (change: SearchChange) => void;
}) {
  const people = usePeopleGroup(organizationId, personId, members);
  const named = useNamedOptions(teams, {
    all: 'All teams',
    find: 'Find a team',
  });

  return (
    <FilterMenu
      active={Boolean(filters.personId || filters.teamId)}
      groups={[
        {
          label: 'Person',
          value: filters.personId ?? '',
          ...people,
          onPick: (value) => onChange({ person: value || null }),
        },
        ...(teams.length > 0
          ? [
              {
                label: 'Team',
                value: filters.teamId ?? '',
                ...named,
                onPick: (value: string) => onChange({ team: value || null }),
              },
            ]
          : []),
      ]}
    />
  );
}
