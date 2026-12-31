'use client';

import type { FilterGroup } from '@/shared/ui/action/FilterMenu';
import type { MemberPage } from './types';
import { usePeopleSearch } from './use-people-search';

const FEW_PEOPLE = 5;

export function usePeopleGroup(
  organizationId: string,
  personId: string,
  first: MemberPage,
): Pick<FilterGroup, 'options' | 'find'> {
  const { text, setText, query, members } = usePeopleSearch(
    organizationId,
    first,
  );
  const many = first.has_more || first.members.length > FEW_PEOPLE;

  const people = members
    .filter(({ user_id }) => query || user_id !== personId)
    .slice(0, many ? FEW_PEOPLE : undefined)
    .map(({ user_id, name }) => ({
      value: user_id,
      label: user_id === personId ? 'You' : name,
    }));

  return {
    options: query
      ? people
      : [
          { value: '', label: 'Everyone' },
          { value: personId, label: 'You' },
          ...people,
        ],
    find: many
      ? { label: 'Find a person', text, onChange: setText }
      : undefined,
  };
}
