'use client';

import { createContext, useContext } from 'react';

type SearchState = {
  open: boolean;
  openSearch: () => void;
  closeSearch: () => void;
};

export const SearchContext = createContext<SearchState | null>(null);

export function useSearch() {
  const context = useContext(SearchContext);
  if (!context) {
    throw new Error('useSearch must be used inside SearchContext');
  }
  return context;
}
