'use client';

import { useEffect, useState } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { membersPath } from '../api/path';
import type { MemberPage } from './types';

const SETTLE_MS = 200;

export function usePeopleSearch(organizationId: string, first: MemberPage) {
  const [text, setText] = useState('');
  const [found, setFound] = useState<MemberPage | null>(null);
  const query = text.trim();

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

  return {
    text,
    setText,
    query,
    members: (query && found ? found : first).members,
  };
}
