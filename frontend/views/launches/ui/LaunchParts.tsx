'use client';

import { useState } from 'react';

import { launchPath, partPath, type Launch } from '@/entities/launch';
import type { MemberPage } from '@/entities/member';
import { RowList } from '@/shared/ui/data/Row';
import {
  SettingAdd,
  SettingRow,
  SettingsCard,
  SettingsGroup,
} from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { AddPersonDialog } from './AddPersonDialog';
import styles from './launches.module.css';
import { LaunchPlanning } from './LaunchPlanning';
import { PartRow } from './PartRow';

const MOST_PARTS = 8;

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
  const { posts, is_planning: planning, has_failed: failed } = launch;
  const [waited] = useState(planning);

  return (
    <SettingsGroup
      heading="Who covers what"
      description={
        planning
          ? launch.retry_at
            ? 'You can leave this page.'
            : 'This usually takes under a minute. You can leave this page.'
          : posts.length > 0
            ? 'Each person tells a different part. Press one to open the post.'
            : undefined
      }
    >
      <SettingsCard>
        {posts.length > 0 && (
          <div className={styles.parts} data-arrived={waited || undefined}>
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
          </div>
        )}
        {posts.length === 0 && (planning || failed) && (
          <LaunchPlanning
            organizationId={organizationId}
            manages={manages}
            launch={launch}
          />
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
        {manages && !planning && posts.length < MOST_PARTS && (
          <SettingAdd onClick={() => setAdding(true)}>Add someone</SettingAdd>
        )}
      </SettingsCard>
      <OverlayPresence>
        {adding && (
          <AddPersonDialog
            organizationId={organizationId}
            path={`${launchPath(organizationId, launch.id)}/people`}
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
