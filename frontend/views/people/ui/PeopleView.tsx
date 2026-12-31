'use client';

import { Plus } from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useState } from 'react';

import type { InvitePage } from '@/entities/invite';
import type { MemberPage } from '@/entities/member';
import { isAdminRole, type MyOrganization } from '@/entities/session';
import type { Team } from '@/entities/team';
import { useSignal } from '@/features/live-updates';
import { withSearchParams } from '@/shared/lib/search-param';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { SettingsLayout } from '@/shared/ui/layout/SettingsSection';
import { Tabs } from '@/shared/ui/layout/Tabs';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { InviteDialog } from './InviteDialog';
import { InviteList } from './InviteList';
import { MemberList } from './MemberList';
import { TeamList } from './TeamList';

export function PeopleView({
  organization,
  personId,
  members,
  teams,
  invites,
  query,
}: {
  organization: MyOrganization;
  personId: string;
  members: MemberPage;
  teams: Team[];
  invites: InvitePage | null;
  query: string | null;
}) {
  const [inviting, setInviting] = useState(false);
  const router = useRouter();
  const params = useSearchParams();
  const manages = isAdminRole(organization.role);
  const to = (tab: string | null) =>
    withSearchParams(`/people?${params.toString()}`, { tab });
  const tabs = [
    { key: 'everyone', label: 'Everyone', href: to(null) },
    ...(manages || teams.length > 0
      ? [{ key: 'teams', label: 'Teams', href: to('teams') }]
      : []),
    ...(manages
      ? [{ key: 'invites', label: 'Invites', href: to('invites') }]
      : []),
  ];
  const asked = params.get('tab');
  const tab = tabs.find(({ key }) => key === asked)?.key ?? 'everyone';
  useSignal('member', (id) => {
    if (tab !== 'everyone' || id === personId) router.refresh();
  });

  return (
    <>
      <SiteHeader
        title="People"
        actions={
          manages && (
            <PanelButton
              variant="primary"
              size="small"
              onClick={() => setInviting(true)}
            >
              <Plus aria-hidden="true" />
              Invite people
            </PanelButton>
          )
        }
      />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <Tabs label="People" tabs={tabs} current={tab} placement="section" />
          {tab === 'everyone' && (
            <MemberList
              organization={organization}
              personId={personId}
              first={members}
              teams={teams}
              query={query}
            />
          )}
          {tab === 'teams' && (
            <TeamList
              organizationId={organization.id}
              teams={teams}
              manages={manages}
            />
          )}
          {tab === 'invites' && invites && (
            <InviteList organizationId={organization.id} first={invites} />
          )}
        </SettingsLayout>
      </PageBody>
      <OverlayPresence>
        {inviting && (
          <InviteDialog
            organization={organization}
            onClose={() => setInviting(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
