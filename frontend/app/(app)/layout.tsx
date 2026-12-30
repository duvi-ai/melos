import { cookies, headers } from 'next/headers';
import { redirect } from 'next/navigation';
import type { ReactNode } from 'react';

import {
  pickCurrentOrg,
  readCurrentOrgId,
  readMe,
} from '@/entities/session/server';
import {
  createOrganization,
  SessionExpired,
  signOut,
  switchOrganization,
} from '@/features/auth';
import { ChatPanel } from '@/features/chat';
import { LiveEventsProvider } from '@/features/live-updates';
import { OrganizationSwitcher } from '@/features/organization-switcher';
import { nameInitials } from '@/shared/lib/initials';
import { safeNext } from '@/shared/lib/safe-next';
import { readSession } from '@/shared/session';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { AppShell, CHAT_COOKIE, SIDEBAR_COOKIE } from '@/widgets/app-shell';
import { ProfileSetupView, WelcomeView } from '@/views/welcome';

export const dynamic = 'force-dynamic';

export default async function AppLayout({ children }: { children: ReactNode }) {
  const session = await readSession();
  if (!session) {
    const requestHeaders = await headers();
    const nextPath = safeNext(requestHeaders.get('x-melos-path'));
    redirect(
      nextPath ? `/sign-in?next=${encodeURIComponent(nextPath)}` : '/sign-in',
    );
  }

  const me = await readMe();
  if (!me) return <SessionExpired />;

  const preferredOrgId = await readCurrentOrgId();
  const currentOrg = pickCurrentOrg(me.organizations, preferredOrgId);
  if (!currentOrg) return <WelcomeView />;

  if (!currentOrg.job_title.trim()) {
    return (
      <ProfileSetupView
        organizationId={currentOrg.id}
        userId={me.id}
        initialName={me.name}
      />
    );
  }

  const jar = await cookies();
  const collapsed = jar.get(SIDEBAR_COOKIE)?.value === 'true';
  const chatOpen = jar.get(CHAT_COOKIE)?.value !== 'false';

  return (
    <LiveEventsProvider key={currentOrg.id} organizationId={currentOrg.id}>
      <AppShell
        name={me.name}
        email={me.email}
        initials={nameInitials(me.name)}
        brand={
          <OrganizationSwitcher
            current={currentOrg}
            organizations={me.organizations}
            onSwitch={switchOrganization}
            onCreate={createOrganization}
            onSignOut={signOut}
          />
        }
        collapsed={collapsed}
        chatOpen={chatOpen}
        chat={
          <ChatPanel
            thread={
              <EmptyState
                compact
                title="Chat is not ready yet"
                description="Your agent arrives once drafting and chat are built."
              />
            }
            composer={null}
          />
        }
      >
        {children}
      </AppShell>
    </LiveEventsProvider>
  );
}
