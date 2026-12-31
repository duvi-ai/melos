'use client';

import { X } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useRef, type ReactNode } from 'react';

import { useSignal } from '@/features/live-updates';
import { Avatar } from '@/shared/ui/data/Avatar';
import styles from './AppShell.module.css';
import { Bell } from './Bell';
import { PrimaryNav } from './PrimaryNav';
import { SearchTrigger } from './SearchTrigger';
import { SidebarTrigger } from './SidebarTrigger';
import { NARROW, useSidebar } from './sidebar-context';

export function Sidebar({
  personId,
  name,
  detail,
  brand,
}: {
  personId: string;
  name: string;
  detail: string;
  brand: ReactNode;
}) {
  const panelRef = useRef<HTMLElement>(null);
  const { collapsed, openMobile, setOpenMobile } = useSidebar();
  const router = useRouter();
  useSignal('profile', () => router.refresh());
  useSignal('organization', () => router.refresh());

  useEffect(() => {
    if (!openMobile) return;
    const media = window.matchMedia(NARROW);
    const panel = panelRef.current;
    const previous = document.activeElement;
    const main = document.getElementById('workbench');
    const wasInert = main?.inert;
    if (main) main.inert = true;
    function targets() {
      if (!panel) return [];
      return Array.from(
        panel.querySelectorAll<HTMLElement>('a[href], button:not(:disabled)'),
      ).filter((node) => node.getClientRects().length > 0);
    }
    function onWidth() {
      if (!media.matches) setOpenMobile(false);
    }
    targets()[0]?.focus();
    function onKey(event: KeyboardEvent) {
      if (document.querySelector('dialog[open], :popover-open')) return;
      if (event.key === 'Escape') {
        event.preventDefault();
        setOpenMobile(false);
      }
      if (event.key !== 'Tab') return;
      const nodes = targets();
      const first = nodes[0];
      const last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      }
      if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    }
    media.addEventListener('change', onWidth);
    document.addEventListener('keydown', onKey);
    return () => {
      media.removeEventListener('change', onWidth);
      document.removeEventListener('keydown', onKey);
      if (main) main.inert = wasInert ?? false;
      if (previous instanceof HTMLElement && previous.isConnected)
        previous.focus({ preventScroll: true });
    };
  }, [openMobile, setOpenMobile]);

  return (
    <>
      {openMobile && (
        <button
          className={styles.backdrop}
          type="button"
          onClick={() => setOpenMobile(false)}
          aria-label="Close navigation"
        />
      )}

      <aside
        ref={panelRef}
        aria-label="Workspace navigation"
        className={styles.sidebar}
        data-collapsed={collapsed || undefined}
        data-open={openMobile || undefined}
      >
        <div className={styles.brandRow}>
          {brand}
          <Bell place="sidebar" />
          <SidebarTrigger rail />
          <button
            className={styles.mobileClose}
            onClick={() => setOpenMobile(false)}
            type="button"
            aria-label="Close navigation"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <SearchTrigger />
        <PrimaryNav />

        <Link
          className={styles.account}
          href="/profile"
          onClick={() => setOpenMobile(false)}
          aria-label={collapsed ? `Profile of ${name}` : undefined}
          data-hint={collapsed ? name : undefined}
        >
          <Avatar id={personId} name={name} />
          <span className={styles.identity}>
            <span className={styles.name}>{name}</span>
            <span className={styles.detail}>{detail}</span>
          </span>
        </Link>
      </aside>
    </>
  );
}
