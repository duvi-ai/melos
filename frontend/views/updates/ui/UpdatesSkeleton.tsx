import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import {
  SettingsCard,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './updates.module.css';

const ROWS = 8;

export function UpdatesSkeleton() {
  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <div className={styles.day}>
            <SkeletonText width="4rem" size="meta" />
            <SettingsCard>
              <RowList>
                {Array.from({ length: ROWS }, (_, index) => (
                  <RowSkeleton key={index} />
                ))}
              </RowList>
            </SettingsCard>
          </div>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
