'use client';

import { MessageCircle } from 'lucide-react';

import { CHAT_PANEL_ID, CHAT_TOGGLE_ID, useChat } from '@/features/chat';
import { useModifierKey } from '@/shared/lib/use-modifier-key';
import styles from './AppShell.module.css';

export function AppFooter() {
  const { open, toggle } = useChat();
  const modifier = useModifierKey();

  return (
    <footer className={styles.footer} aria-label="Chat">
      <button
        id={CHAT_TOGGLE_ID}
        className={styles.chatTab}
        type="button"
        onClick={toggle}
        aria-expanded={open}
        aria-controls={CHAT_PANEL_ID}
        aria-haspopup="dialog"
        title={`Chat (${modifier}J)`}
      >
        <MessageCircle size={14} aria-hidden="true" />
        Chat
      </button>
    </footer>
  );
}
