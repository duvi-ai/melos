import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import {
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

const ROWS = 3;

export function LaunchesSkeleton() {
  return (
    <>
      <SiteHeader title="Launches" />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <SettingsGroup heading="Coming up">
            <SettingsCard>
              <RowList>
                {Array.from({ length: ROWS }, (_, index) => (
                  <RowSkeleton key={index} mark={false}>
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
