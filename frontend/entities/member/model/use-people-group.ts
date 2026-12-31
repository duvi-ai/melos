'use client';

import { useEffect, useState } from 'react';

import { apiFetch } from '@/shared/api/browser';
import type { FilterGroup } from '@/shared/ui/action/FilterMenu';
import { membersPath } from '../api/path';
import type { MemberPage } from './types';

const SETTLE_MS = 200;
const FEW_PEOPLE = 5;

export function usePeopleGroup(
  organizationId: string,
  personId: string,
  first: MemberPage,
): Pick<FilterGroup, 'options' | 'find'> {
  const [text, setText] = useState('');
  const [found, setFound] = useState<MemberPage | null>(null);
  const query = text.trim();
  const many = first.has_more || first.members.length > FEW_PEOPLE;

  useEffect(() => {
    if (!query) return;
    const stop = new AbortController();
    const timer = setTimeout(async () => {
      try {
        setFound(
          await apiFetch<MemberPage>(membersPath(organizationId, { query }), {
            signal: stop.signal,
          }),
        );
      } catch {
        return;
      }
    }, SETTLE_MS);
    return () => {
      clearTimeout(timer);
      stop.abort();
    };
  }, [organizationId, query]);

  const people = (query && found ? found : first).members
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
