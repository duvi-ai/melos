'use client';

import { signOut } from '@/features/auth';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export function ProfileView({ email }: { email: string }) {
  return (
    <>
      <SiteHeader title="Profile" />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <SettingsGroup heading="Account">
            <SettingsCard>
              <SettingRow label="Sign out" description={email}>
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
