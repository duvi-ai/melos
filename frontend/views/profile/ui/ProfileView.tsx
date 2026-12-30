'use client';

import { useRouter } from 'next/navigation';

import { notesPath, type Note } from '@/entities/note';
import {
  profilePath,
  voiceSamplesPath,
  type Profile,
  type VoiceSample,
} from '@/entities/profile';
import type { Me } from '@/entities/session';
import { signOut } from '@/features/auth';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { SavedInput, SavedTextarea } from '@/shared/ui/form/SavedText';
import { SavedWords } from '@/shared/ui/form/SavedWords';
import { TimeZoneRow } from '@/shared/ui/form/TimeZoneRow';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { TextItems } from './TextItems';
import { WritesPostsRow } from './WritesPostsRow';

function patch(path: string, changes: object): Promise<unknown> {
  return apiFetch(path, {
    method: 'PATCH',
    body: JSON.stringify(changes),
    keepalive: true,
  });
}

export function ProfileView({
  organizationId,
  me,
  profile,
  samples,
  notes,
  timeZones,
}: {
  organizationId: string;
  me: Me;
  profile: Profile;
  samples: VoiceSample[];
  notes: Note[];
  timeZones: string[];
}) {
  const router = useRouter();
  const path = profilePath(organizationId);
  useSignal('note', () => router.refresh());

  return (
    <>
      <SiteHeader title="Profile" />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <SettingsGroup heading="About you">
            <SettingsCard>
              <SavedInput
                label="Name"
                autoComplete="name"
                missing="Enter your name."
                most={80}
                value={me.name}
                save={(name) => patch('/me', { name })}
              />
              <SavedInput
                label="Job"
                autoComplete="organization-title"
                missing="Enter your job."
                most={80}
                value={profile.job_title}
                save={(job_title) => patch(path, { job_title })}
              />
              <TimeZoneRow
                description="Melos plans your days in it"
                value={me.time_zone}
                timeZones={timeZones}
                save={(time_zone) => patch('/me', { time_zone })}
              />
              <SavedTextarea
                label="About"
                placeholder="What you work on, and what you care about"
                most={1000}
                value={profile.about}
                save={(about) => patch(path, { about })}
              />
              <WritesPostsRow
                value={profile.writes_posts}
                save={(writes_posts) => patch(path, { writes_posts })}
              />
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup
            heading="How you sound"
            description="Paste things you wrote. Melos learns your voice from them, and only you can see them."
          >
            <SettingsCard>
              <TextItems
                kind={{
                  path: voiceSamplesPath(organizationId),
                  longest: 3000,
                  rows: 8,
                  thing: 'this',
                  addTitle: 'Add something you wrote',
                  editTitle: 'Something you wrote',
                  description:
                    'A post, an email, a message. Paste it as it is.',
                }}
                items={samples}
                most={5}
                addLabel={
                  samples.length > 0 ? 'Add another' : 'Add something you wrote'
                }
              />
              <SavedWords
                label="Words you never use"
                value={profile.banned_words}
                save={(banned_words) => patch(path, { banned_words })}
              />
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup
            heading="What Melos remembers"
            description="Only you can see these. Melos adds to them as you talk."
          >
            <SettingsCard>
              <TextItems
                kind={{
                  path: notesPath(organizationId),
                  longest: 280,
                  rows: 3,
                  thing: 'this note',
                  addTitle: 'Add a note',
                  editTitle: 'Change this note',
                  description:
                    'One short fact, such as "Never name customers".',
                }}
                items={notes}
                most={100}
                addLabel="Add a note"
              />
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup heading="Account">
            <SettingsCard>
              <SettingRow label="Sign out" description={me.email}>
                <PanelButton size="small" onClick={() => void signOut()}>
                  Sign out
                </PanelButton>
              </SettingRow>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
