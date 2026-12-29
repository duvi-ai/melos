import type { ReactNode } from 'react';

import { ChatDock } from '@/features/chat';
import { AppFooter } from './AppFooter';
import styles from './AppShell.module.css';
import { ShellProviders } from './ShellProviders';
import { Sidebar } from './Sidebar';

export function AppShell({
  name,
  email,
  initials,
  brand,
  collapsed,
  chatOpen,
  chat,
  children,
}: {
  name: string;
  email: string;
  initials: string;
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
            name={name}
            email={email}
            initials={initials}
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
