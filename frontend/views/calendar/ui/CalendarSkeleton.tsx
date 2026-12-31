'use client';

import { useSearchParams } from 'next/navigation';

import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './calendar.module.css';

const DAYS = [2, 1, 2, 1, 1];
const ARROW = 'var(--layout-control-height-small)';

export function CalendarSkeleton() {
  const isCurrent = !useSearchParams().has('week');

  return (
    <>
      <SiteHeader
        title={
          isCurrent ? 'This week' : <SkeletonText width="6rem" size="small" />
        }
        actions={
          <>
            <SkeletonControl width={ARROW} size="small" />
            <SkeletonControl width={ARROW} size="small" />
          </>
        }
      />
      <PageBody flush layout="workspace">
        <div className={styles.calendar} data-fill aria-busy="true">
          <div className={styles.week}>
            {DAYS.map((posts, day) => (
              <div key={day} className={styles.day}>
                <div className={styles.dayName}>
                  <SkeletonText width="6rem" size="small" />
                </div>
                <div className={styles.posts}>
                  {Array.from({ length: posts }, (_, index) => (
                    <div key={index} className={styles.post}>
                      <div className={styles.open}>
                        <SkeletonText width="4rem" size="small" />
                        <SkeletonText width="85%" size="small" />
                        <SkeletonText width="3rem" size="meta" />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </PageBody>
    </>
  );
}
