'use client';

import { useEffect, useRef, useSyncExternalStore, type ReactNode } from 'react';

import { useDialog } from '@/shared/ui/overlay/use-dialog';
import { CHAT_PANEL_ID, CHAT_TOGGLE_ID, useChat } from '../model/chat-context';
import styles from './chat.module.css';

const MOBILE = '(max-width: 48rem)';

function subscribeMobile(callback: () => void) {
  const media = window.matchMedia(MOBILE);
  media.addEventListener('change', callback);
  return () => media.removeEventListener('change', callback);
}

function isMobile() {
  return window.matchMedia(MOBILE).matches;
}

export function ChatDock({ children }: { children: ReactNode }) {
  const { open, setOpen } = useChat();
  const mobile = useSyncExternalStore(subscribeMobile, isMobile, () => false);
  const dialogRef = useDialog(open && mobile, false);
  const dockRef = useRef<HTMLElement>(null);
  const wasOpen = useRef(open);

  useEffect(() => {
    if (open && !wasOpen.current && !mobile) {
      dockRef.current
        ?.querySelector<HTMLElement>('textarea:not(:disabled)')
        ?.focus();
    }
    if (!open && wasOpen.current) {
      document.getElementById(CHAT_TOGGLE_ID)?.focus();
    }
    wasOpen.current = open;
  }, [open, mobile]);

  useEffect(() => {
    if (!open || mobile) return;
    function onEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape' || event.defaultPrevented) return;
      if (document.querySelector('dialog[open], :popover-open')) return;
      event.preventDefault();
      setOpen(false);
    }
    document.addEventListener('keydown', onEscape);
    return () => document.removeEventListener('keydown', onEscape);
  }, [open, mobile, setOpen]);

  return (
    <aside
      ref={dockRef}
      id={CHAT_PANEL_ID}
      role={open && !mobile ? 'dialog' : undefined}
      className={styles.dock}
      data-open={(open && !mobile) || undefined}
      aria-label="Chat"
      aria-hidden={!open}
      inert={!open}
    >
      {!mobile && children}
      {mobile && (
        <dialog
          ref={dialogRef}
          className={styles.mobilePanel}
          tabIndex={-1}
          aria-label="Chat"
          onCancel={(event) => {
            event.preventDefault();
            setOpen(false);
          }}
        >
          {children}
        </dialog>
      )}
    </aside>
  );
}
