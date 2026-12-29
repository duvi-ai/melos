'use client';

import { createContext, useContext } from 'react';

export const NARROW = '(max-width: 68.75rem)';

type SidebarState = {
  collapsed: boolean;
  openMobile: boolean;
  setOpenMobile: (open: boolean) => void;
  toggle: () => void;
};

export const SidebarContext = createContext<SidebarState | null>(null);

export function useSidebar() {
  const context = useContext(SidebarContext);
  if (!context) {
    throw new Error('useSidebar must be used inside SidebarContext');
  }
  return context;
}
