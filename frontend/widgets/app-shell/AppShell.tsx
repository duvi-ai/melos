import type { ReactNode } from 'react';

import { ChatDock } from '@/features/chat';
import { AppFooter } from './AppFooter';
import styles from './AppShell.module.css';
import { ShellProviders } from './ShellProviders';
import { Sidebar } from './Sidebar';

export function AppShell({
  personId,
  name,
  detail,
  brand,
  collapsed,
  chatOpen,
  chat,
  children,
}: {
  personId: string;
  name: string;
  detail: string;
  brand: ReactNode;
  collapsed: boolean;
  chatOpen: boolean;
  chat: ReactNode;
  children: ReactNode;
}) {
  return (
    <ShellProviders defaultCollapsed={collapsed} defaultChatOpen={chatOpen}>
      <a className={styles.skip} href="#main">
        Skip to content
      </a>
      <div className={styles.shell}>
        <div className={styles.shellMain}>
          <Sidebar
            personId={personId}
            name={name}
            detail={detail}
            brand={brand}
          />
          <div className={styles.workbench} id="workbench">
            <div className={styles.workspace} data-workspace>
              <main id="main" tabIndex={-1} className={styles.inset}>
                {children}
              </main>
            </div>
            <ChatDock>{chat}</ChatDock>
          </div>
        </div>
        <AppFooter />
      </div>
    </ShellProviders>
  );
}
