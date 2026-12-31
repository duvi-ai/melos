'use client';

import { MessageCircle } from 'lucide-react';

import { CHAT_PANEL_ID, CHAT_TOGGLE_ID, useChat } from '@/features/chat';
import { useModifierKey } from '@/shared/lib/use-modifier-key';
import styles from './AppShell.module.css';
import { useMessages } from './messages-context';

export function AppFooter() {
  const { open, toggle } = useChat();
  const { hasNew } = useMessages();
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
        aria-label={hasNew ? 'Chat, new message' : undefined}
        data-hint={`Chat (${modifier}J)`}
      >
        <span className={styles.chatIcon} data-new={hasNew || undefined}>
          <MessageCircle size={14} aria-hidden="true" />
        </span>
        Chat
      </button>
    </footer>
  );
}
