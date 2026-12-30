import { cookies, headers } from 'next/headers';
import { redirect } from 'next/navigation';
import type { ReactNode } from 'react';

import { readBell } from '@/entities/bell/server';
import { readCurrent } from '@/entities/session/server';
import { SessionExpired } from '@/features/auth';
import { ChatPanel } from '@/features/chat';
import { LiveUpdates } from '@/features/live-updates';
import { safeNext } from '@/shared/lib/safe-next';
import { readSession } from '@/shared/session';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { ProfileSetupView, WelcomeView } from '@/views/welcome';
import {
  AppShell,
  CHAT_COOKIE,
  OrganizationSwitcher,
  SIDEBAR_COOKIE,
} from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default async function AppLayout({ children }: { children: ReactNode }) {
  if (!(await readSession())) {
    const next = safeNext((await headers()).get('x-melos-path'));
    redirect(next ? `/sign-in?next=${encodeURIComponent(next)}` : '/sign-in');
  }

  const current = await readCurrent();
  if (!current) return <SessionExpired />;

  const { me, organization } = current;
  if (!organization) return <WelcomeView />;

  if (me.organizations.every(({ job_title }) => !job_title))
    return (
      <ProfileSetupView
        organizationId={organization.id}
        personId={me.id}
        initialName={me.name}
      />
    );

  const [jar, bell] = await Promise.all([cookies(), readBell(organization.id)]);

  return (
    <LiveUpdates key={organization.id} organizationId={organization.id}>
      <AppShell
        organizationId={organization.id}
        bell={bell}
        personId={me.id}
        name={me.name}
        detail={organization.job_title || me.email}
        brand={
          <OrganizationSwitcher
            current={organization}
            organizations={me.organizations}
          />
        }
        collapsed={jar.get(SIDEBAR_COOKIE)?.value === 'true'}
        chatOpen={jar.get(CHAT_COOKIE)?.value === 'true'}
        chat={
          <ChatPanel
            thread={
              <EmptyState
                compact
                title="Your agent isn't here yet"
                description="This is where you'll talk to it about your posts."
              />
            }
            composer={null}
          />
        }
      >
        {children}
      </AppShell>
    </LiveUpdates>
  );
}
