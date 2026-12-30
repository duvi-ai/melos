import type { ReactNode } from 'react';

import type { BellPage } from '@/entities/bell';
import { ChatDock } from '@/features/chat';
import { AppFooter } from './AppFooter';
import styles from './AppShell.module.css';
import { BellProvider } from './bell-context';
import { SearchLayer } from './SearchLayer';
import { ShellProviders } from './ShellProviders';
import { Sidebar } from './Sidebar';

export function AppShell({
  organizationId,
  personId,
  name,
  detail,
  brand,
  collapsed,
  chatOpen,
  chat,
  bell,
  children,
}: {
  organizationId: string;
  personId: string;
  name: string;
  detail: string;
  brand: ReactNode;
  collapsed: boolean;
  chatOpen: boolean;
  chat: ReactNode;
  bell: BellPage;
  children: ReactNode;
}) {
  return (
    <ShellProviders defaultCollapsed={collapsed} defaultChatOpen={chatOpen}>
      <BellProvider organizationId={organizationId} first={bell}>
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
        <SearchLayer organizationId={organizationId} personId={personId} />
      </BellProvider>
    </ShellProviders>
  );
}
