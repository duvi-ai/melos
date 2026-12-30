import {
  SettingRow,
  SettingsCard,
  SettingsControl,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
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
              <SettingRow
                label="Name"
                description={<SkeletonText width="8rem" size="small" />}
              />
              <SettingRow
                label="Time zone"
                description="Decides when a day starts and ends"
              >
                <SettingsControl>
                  <SkeletonControl />
                </SettingsControl>
              </SettingRow>
              <SettingRow
                label="Your role"
                description={<SkeletonText width="12rem" size="small" />}
              >
                <SkeletonText width="3rem" size="small" />
              </SettingRow>
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup heading="Writing" description="For everyone's posts.">
            <SettingsCard>
              <SettingRow
                label="Rules"
                description={<SkeletonText width="16rem" size="small" />}
              />
              <SettingRow
                label="Private words"
                description={<SkeletonText width="16rem" size="small" />}
              />
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup heading="Leave">
            <SettingsCard>
              <SettingRow
                label={<SkeletonText width="9rem" />}
                description="Your posts and updates stay here. Your notes and samples are deleted."
              >
                <SkeletonControl width="3.5rem" size="small" />
              </SettingRow>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
