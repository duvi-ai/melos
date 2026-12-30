import {
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
  SettingsStack,
} from '@/shared/ui/layout/SettingsSection';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './ConnectionsView.module.css';

export function ConnectionsSkeleton() {
  return (
    <>
      <SiteHeader title="Connections" />
      <PageBody layout="settings">
        <SettingsLayout busy>
          <SettingsStack>
            <SettingsGroup heading="Connected agents">
              <SettingsCard>
                <div className={styles.skeletonRows}>
                  {[0, 1, 2].map((index) => (
                    <div key={index} className={styles.skeletonRow}>
                      <div className={styles.instructions}>
                        <SkeletonText width="10rem" size="small" />
                        <SkeletonText width="7rem" size="small" />
                      </div>
                      <SkeletonControl width="2rem" />
                    </div>
                  ))}
                </div>
              </SettingsCard>
            </SettingsGroup>
          </SettingsStack>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
