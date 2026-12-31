'use client';

import { Search } from 'lucide-react';

import { useModifierKey } from '@/shared/lib/use-modifier-key';
import styles from './AppShell.module.css';
import { useSearch } from './search-context';
import { useSidebar } from './sidebar-context';

export function SearchTrigger() {
  const { open, openSearch } = useSearch();
  const { collapsed } = useSidebar();
  const modifier = useModifierKey();

  return (
    <div className={styles.searchRow}>
      <button
        type="button"
        className={`${styles.item} ${styles.searchTrigger}`}
        onClick={openSearch}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-keyshortcuts={modifier === '⌘' ? 'Meta+K' : 'Control+K'}
        aria-label={collapsed ? 'Search' : undefined}
        data-hint={`Search (${modifier}K)`}
      >
        <Search className={styles.icon} aria-hidden="true" />
        <span className={styles.label}>Search</span>
        <kbd className={styles.searchKeys}>{modifier}K</kbd>
      </button>
    </div>
  );
}
