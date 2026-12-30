import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export function SettingsSkeleton() {
  return (
    <>
      <SiteHeader title="Settings" />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <SettingsGroup heading="General">
            <SettingsCard>
              {['Name', 'Time zone', 'Your role'].map((label) => (
                <SettingRow
                  key={label}
                  label={label}
                  description={<SkeletonText width="12rem" size="small" />}
                />
              ))}
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup heading="Leave">
            <SettingsCard>
              <SettingRow
                label={<SkeletonText width="9rem" />}
                description="Your posts and updates stay here"
              />
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
