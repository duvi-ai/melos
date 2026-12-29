'use client';

import { PanelRightClose } from 'lucide-react';
import type { ReactNode } from 'react';

import { useChat } from '../model/chat-context';
import styles from './chat.module.css';

export function ChatPanel({
  thread,
  composer,
}: {
  thread: ReactNode;
  composer: ReactNode;
}) {
  const { setOpen } = useChat();

  return (
    <section className={styles.panel} aria-label="Chat">
      <header className={styles.head}>
        <span className={styles.headTitle}>Chat</span>
        <button
          className={styles.close}
          type="button"
          onClick={() => setOpen(false)}
          aria-label="Close chat"
        >
          <PanelRightClose size={18} aria-hidden="true" />
        </button>
      </header>
      <div className={styles.body}>{thread}</div>
      {composer}
    </section>
  );
}
