import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { BackToLaunches } from './BackToLaunches';

const ROWS = 4;

export function LaunchSkeleton() {
  return (
    <>
      <SiteHeader title="Launch" back={<BackToLaunches />} />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <SettingsGroup heading="The launch">
            <SettingsCard>
              <SettingRow
                label="Day"
                description={<SkeletonText width="9rem" size="small" />}
              />
              <SettingRow
                label="What’s true about it"
                description={<SkeletonText width="20rem" size="small" />}
              />
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup heading="Who covers what">
            <SettingsCard>
              <RowList>
                {Array.from({ length: ROWS }, (_, index) => (
                  <RowSkeleton key={index}>
                    <SkeletonText width="4rem" size="small" />
                  </RowSkeleton>
                ))}
              </RowList>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
