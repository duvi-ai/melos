'use client';

import { Plus } from 'lucide-react';
import { useState } from 'react';

import { launchesPath, type Launch, type LaunchPage } from '@/entities/launch';
import { useSignal } from '@/features/live-updates';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { ListMore } from '@/shared/ui/data/ListMore';
import { RowList } from '@/shared/ui/data/Row';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import {
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { LaunchRow } from './LaunchRow';
import { NewLaunchDialog } from './NewLaunchDialog';

export function LaunchesView({
  organizationId,
  manages,
  today,
  first,
}: {
  organizationId: string;
  manages: boolean;
  today: string;
  first: LaunchPage;
}) {
  const [adding, setAdding] = useState(false);
  const page = useCursorPage<Launch, LaunchPage>({
    first,
    select: ({ launches }) => launches,
    identify: ({ id }) => id,
    path: (cursor) => launchesPath(organizationId, cursor),
    fallbackError: 'Unable to load more launches. Try again.',
  });
  useSignal('launch', page.revalidate);
  useSignal('post', (id) => {
    if (page.items.some(({ posts }) => posts.some((post) => post.id === id)))
      page.revalidate();
  });

  const groups = [
    {
      heading: 'Coming up',
      launches: page.items.filter(({ day }) => day >= today).reverse(),
    },
    {
      heading: 'Launched',
      launches: page.items.filter(({ day }) => day < today),
    },
  ].filter(({ launches }) => launches.length > 0);

  return (
    <>
      <SiteHeader
        title="Launches"
        actions={
          manages && (
            <PanelButton
              variant="primary"
              size="small"
              onClick={() => setAdding(true)}
            >
              <Plus aria-hidden="true" />
              New launch
            </PanelButton>
          )
        }
      />
      <PageBody flush layout="settings">
        <SettingsLayout>
          {groups.length === 0 && (
            <EmptyState
              title="No launches yet"
              description={
                manages
                  ? 'Say what you are launching and when. Everyone who worked on it gets their own part to tell.'
                  : 'When a team lead adds one, everyone who worked on it gets their own part to tell.'
              }
            />
          )}
          {groups.map(({ heading, launches }) => (
            <SettingsGroup key={heading} heading={heading}>
              <SettingsCard>
                <RowList>
                  {launches.map((launch) => (
                    <LaunchRow key={launch.id} launch={launch} today={today} />
                  ))}
                </RowList>
              </SettingsCard>
            </SettingsGroup>
          ))}
          <ListMore
            more={page.cursor !== null}
            pending={page.pending}
            error={page.error}
            onMore={() => void page.loadMore()}
          />
        </SettingsLayout>
      </PageBody>
      <OverlayPresence>
        {adding && (
          <NewLaunchDialog
            organizationId={organizationId}
            today={today}
            onClose={() => setAdding(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
