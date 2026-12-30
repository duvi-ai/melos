import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import {
  SettingsCard,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { TabsSkeleton } from '@/shared/ui/layout/Tabs';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

const ROWS = 6;

export function PeopleSkeleton() {
  return (
    <>
      <SiteHeader title="People" />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <TabsSkeleton label="People" tabs={2} placement="section" />
          <SettingsCard>
            <RowList>
              {Array.from({ length: ROWS }, (_, index) => (
                <RowSkeleton key={index} />
              ))}
            </RowList>
          </SettingsCard>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
