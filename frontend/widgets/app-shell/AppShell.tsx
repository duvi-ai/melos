import type { ReactNode } from 'react';

import type { BellPage } from '@/entities/bell';
import type { MessagePage } from '@/entities/message';
import { ChatDock } from '@/features/chat';
import { AppFooter } from './AppFooter';
import styles from './AppShell.module.css';
import { BellProvider } from './bell-context';
import { Chat } from './Chat';
import { MessagesProvider } from './messages-context';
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
  messages,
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
  messages: MessagePage;
  bell: BellPage;
  children: ReactNode;
}) {
  return (
    <ShellProviders defaultCollapsed={collapsed} defaultChatOpen={chatOpen}>
      <MessagesProvider organizationId={organizationId} first={messages}>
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
                <ChatDock>
                  <Chat />
                </ChatDock>
              </div>
            </div>
            <AppFooter />
          </div>
          <SearchLayer organizationId={organizationId} personId={personId} />
        </BellProvider>
      </MessagesProvider>
    </ShellProviders>
  );
}
