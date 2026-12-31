'use client';

import { useState } from 'react';

import { launchPath, partPath, type Launch } from '@/entities/launch';
import type { MemberPage } from '@/entities/member';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import { FormError } from '@/shared/ui/form/FormError';
import {
  SettingAdd,
  SettingRow,
  SettingsCard,
  SettingsGroup,
} from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { AddPersonDialog } from './AddPersonDialog';
import { PartRow } from './PartRow';

const MOST_PARTS = 8;
const PLANNING_ROWS = 3;

export function LaunchParts({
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
  const [adding, setAdding] = useState(false);
  const { pending, error, run } = useWrite();
  const { posts, is_planning: planning, has_failed: failed } = launch;
  const path = launchPath(organizationId, launch.id);

  return (
    <SettingsGroup
      heading="Who covers what"
      description={
        planning
          ? 'Melos is reading the updates and planning who tells what. It takes about a minute.'
          : posts.length > 0
            ? 'Each person tells a different part. Press one to open the post.'
            : undefined
      }
    >
      <SettingsCard>
        {posts.length > 0 && (
          <RowList>
            {posts.map((post) => (
              <PartRow
                key={post.id}
                path={partPath(organizationId, launch.id, post.id)}
                post={post}
                own={post.person.id === personId}
                manages={manages}
                today={today}
                launchDay={launch.day}
              />
            ))}
          </RowList>
        )}
        {posts.length === 0 && planning && (
          <RowList>
            {Array.from({ length: PLANNING_ROWS }, (_, index) => (
              <RowSkeleton key={index} />
            ))}
          </RowList>
        )}
        {posts.length === 0 && !planning && failed && (
          <SettingRow
            label="Melos couldn’t plan the posts"
            description="The model didn’t give an answer that can be used."
          >
            {manages && (
              <PanelButton
                size="small"
                pending={pending}
                onClick={() =>
                  void run(
                    () => apiFetch(`${path}/plan`, { method: 'POST' }),
                    'Unable to start again. Try once more.',
                  )
                }
              >
                Try again
              </PanelButton>
            )}
          </SettingRow>
        )}
        {posts.length === 0 && !planning && !failed && (
          <SettingRow
            label="Nobody has a part yet"
            description={
              manages
                ? 'Melos found no updates about this. Add who should tell about it.'
                : undefined
            }
          />
        )}
        {error && <FormError message={error} />}
        {manages && !planning && posts.length < MOST_PARTS && (
          <SettingAdd onClick={() => setAdding(true)}>Add someone</SettingAdd>
        )}
      </SettingsCard>
      <OverlayPresence>
        {adding && (
          <AddPersonDialog
            organizationId={organizationId}
            path={`${path}/people`}
            personId={personId}
            taken={posts.map(({ person }) => person.id)}
            members={members}
            onClose={() => setAdding(false)}
          />
        )}
      </OverlayPresence>
    </SettingsGroup>
  );
}
