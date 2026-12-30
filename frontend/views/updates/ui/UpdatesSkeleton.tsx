import { Skeleton } from '@/shared/ui/status/Skeleton';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './UpdatesView.module.css';

export function UpdatesSkeleton() {
  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody layout="settings">
        <div className={styles.skeletonWrap} aria-busy="true">
          <div className={styles.skeletonToolbar}>
            <SkeletonControl width="16rem" />
            <SkeletonControl width="8rem" />
            <SkeletonControl width="8rem" />
          </div>
          <SkeletonText width="5rem" size="small" />
          <div className={styles.rows}>
            {[0, 1, 2, 3, 4].map((index) => (
              <div key={index} className={styles.skeletonRow}>
                <Skeleton
                  width="2rem"
                  height="2rem"
                  radius="var(--radius-round)"
                />
                <div className={styles.rowBody}>
                  <SkeletonText width="80%" size="small" />
                  <SkeletonText width="35%" size="small" />
                </div>
                <SkeletonText width="3rem" size="small" />
              </div>
            ))}
          </div>
        </div>
      </PageBody>
    </>
  );
}
