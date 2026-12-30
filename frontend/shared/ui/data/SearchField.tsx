'use client';

import { Search } from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useState, useTransition } from 'react';

import {
  SEARCH_MAX,
  SEARCH_PARAM,
  readSearchText,
} from '@/shared/lib/search-text';
import { Input } from '@/shared/ui/field/Input';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import styles from './SearchField.module.css';

const SETTLE_MS = 300;

export function SearchField({
  label,
  place,
}: {
  label: string;
  place?: 'header';
}) {
  const router = useRouter();
  const params = useSearchParams();
  const applied = readSearchText(params.get(SEARCH_PARAM)) ?? '';
  const [draft, setDraft] = useState(applied);
  const [seen, setSeen] = useState(applied);
  const [pushed, setPushed] = useState(applied);
  const [pending, start] = useTransition();

  if (applied !== seen) {
    setSeen(applied);
    if (applied !== pushed) {
      setPushed(applied);
      setDraft(applied);
    }
  }

  useEffect(() => {
    const next = readSearchText(draft) ?? '';
    if (next === applied) return;
    const timer = setTimeout(() => {
      const query = new URLSearchParams(params.toString());
      if (next) query.set(SEARCH_PARAM, next);
      else query.delete(SEARCH_PARAM);
      setPushed(next);
      start(() => router.replace(`?${query.toString()}`, { scroll: false }));
    }, SETTLE_MS);
    return () => clearTimeout(timer);
  }, [draft, applied, params, router]);

  const field = (
    <Input
      type="search"
      className={styles.field}
      value={draft}
      maxLength={SEARCH_MAX}
      onChange={(event) => setDraft(event.target.value)}
      placeholder={label}
      aria-label={label}
      aria-busy={pending || undefined}
    />
  );

  if (!place) return field;

  return (
    <div className={styles.header} data-header-search>
      <Search aria-hidden="true" />
      {field}
    </div>
  );
}

export function HeaderSearchSkeleton() {
  return (
    <div className={styles.header} data-header-search>
      <SkeletonControl size="small" />
    </div>
  );
}
