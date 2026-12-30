import { Row, RowList } from '@/shared/ui/data/Row';
import {
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

const ROWS = 2;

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
                {Array.from({ length: ROWS }, (_, index) => (
                  <Row
                    key={index}
                    name={<SkeletonText width="9rem" />}
                    detail={<SkeletonText width="6rem" size="meta" />}
                  />
                ))}
              </RowList>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
