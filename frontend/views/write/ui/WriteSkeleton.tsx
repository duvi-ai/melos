import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './write.module.css';

const ROWS = 6;
const LINES = ['90%', '96%', '72%', '94%', '48%'];

export function WriteSkeleton() {
  return (
    <>
      <SiteHeader title="Write" />
      <PageBody flush layout="workspace">
        <div className={styles.columns} data-fill aria-busy="true">
          <div className={styles.list}>
            {Array.from({ length: ROWS }, (_, index) => (
              <div key={index} className={styles.row}>
                <SkeletonText width="1.75rem" size="heading" />
                <span className={styles.rowMain}>
                  <SkeletonText width="9rem" size="small" />
                  <SkeletonText width="4rem" size="meta" />
                </span>
              </div>
            ))}
          </div>
          <div className={styles.pane}>
            <div className={styles.main}>
              <div className={styles.post}>
                <SkeletonText width="14rem" size="heading" />
                <div className={styles.card}>
                  {LINES.map((width) => (
                    <SkeletonText key={width} width={width} />
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </PageBody>
    </>
  );
}
