'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useEffectEvent, useState } from 'react';

import { launchPath, type Launch } from '@/entities/launch';
import type { MemberPage } from '@/entities/member';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { RowMenu } from '@/shared/ui/action/RowMenu';
import { SettingsLayout } from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { MOST_NAME } from '../model/limits';
import { BackToLaunches } from './BackToLaunches';
import { LaunchFacts } from './LaunchFacts';
import { LaunchParts } from './LaunchParts';
import { WordsDialog } from './WordsDialog';

export function LaunchView({
  organizationId,
  personId,
  manages,
  today,
  launch,
  members,
}: {
  organizationId: string;
  personId: string;
  manages: boolean;
  today: string;
  launch: Launch;
  members: MemberPage;
}) {
  const router = useRouter();
  const [renaming, setRenaming] = useState(false);
  const { error, run } = useRequest();
  const path = launchPath(organizationId, launch.id);
  useSignal('launch', (id) => {
    if (id === launch.id) router.refresh();
  });
  useSignal('post', (id) => {
    if (launch.posts.some((post) => post.id === id)) router.refresh();
  });
  const catchUp = useEffectEvent(() => {
    if (launch.is_planning) router.refresh();
  });
  useEffect(() => catchUp(), []);

  function change(changes: Partial<Launch>) {
    return apiFetch(path, { method: 'PATCH', body: JSON.stringify(changes) });
  }

  return (
    <>
      <SiteHeader
        title={launch.name}
        back={<BackToLaunches />}
        actions={
          manages && (
            <RowMenu
              label={`Options for ${launch.name}`}
              items={[
                { label: 'Rename', onSelect: () => setRenaming(true) },
                {
                  label: 'Delete launch',
                  title: `Delete ${launch.name}?`,
                  description:
                    'Posts their authors edited stay with them. The others are deleted too.',
                  confirmLabel: 'Delete launch',
                  failure: 'Unable to delete this launch. Try again.',
                  action: async () => {
                    await apiFetch(path, { method: 'DELETE' });
                    router.push('/launches');
                  },
                },
              ]}
            />
          )
        }
      />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <LaunchFacts
            launch={launch}
            editable={manages}
            today={today}
            error={error}
            onMove={(day) =>
              void run(
                () => change({ day }),
                'Unable to move this launch. Try again.',
              )
            }
            save={(facts) => change({ facts })}
          />
          <LaunchParts
            organizationId={organizationId}
            personId={personId}
            manages={manages}
            today={today}
            launch={launch}
            members={members}
          />
        </SettingsLayout>
      </PageBody>
      <OverlayPresence>
        {renaming && (
          <WordsDialog
            title="Rename launch"
            label="Name"
            value={launch.name}
            most={MOST_NAME}
            failure="Unable to rename this launch. Try again."
            save={(name) => change({ name })}
            onClose={() => setRenaming(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
