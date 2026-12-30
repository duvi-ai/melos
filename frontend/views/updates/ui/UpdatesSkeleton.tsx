import { RowList, RowSkeleton } from '@/shared/ui/data/Row';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './updates.module.css';

const ROWS = 8;

export function UpdatesSkeleton() {
  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody flush layout="workspace">
        <div className={styles.views} data-fill aria-busy>
          <div className={styles.feed}>
            <div className={styles.column}>
              <div className={styles.day}>
                <SkeletonText width="4rem" size="small" />
              </div>
              <RowList>
                {Array.from({ length: ROWS }, (_, index) => (
                  <RowSkeleton key={index} />
                ))}
              </RowList>
            </div>
          </div>
        </div>
      </PageBody>
    </>
  );
}
