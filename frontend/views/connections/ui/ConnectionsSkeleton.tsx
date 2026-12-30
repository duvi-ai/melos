import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import {
  SettingAdd,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export function ConnectionsSkeleton() {
  return (
    <>
      <SiteHeader title="Connections" />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <SettingsGroup
            heading="Your coding agents"
            description="They tell Melos what you finished."
          >
            <SettingsCard>
              <RowList>
                <RowSkeleton mark={false} />
              </RowList>
              <SettingAdd disabled>Connect a coding agent</SettingAdd>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
