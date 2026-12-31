'use client';

import { useState } from 'react';

import type { FilterGroup } from './FilterMenu';

const FEW = 5;

export function useNamedOptions(
  items: { id: string; name: string }[],
  { all, find }: { all: string; find: string },
): Pick<FilterGroup, 'options' | 'find'> {
  const [text, setText] = useState('');
  const wanted = text.trim().toLowerCase();
  const named = items
    .filter(({ name }) => name.toLowerCase().includes(wanted))
    .slice(0, FEW)
    .map(({ id, name }) => ({ value: id, label: name }));

  return {
    options: wanted ? named : [{ value: '', label: all }, ...named],
    find:
      items.length > FEW ? { label: find, text, onChange: setText } : undefined,
  };
}
