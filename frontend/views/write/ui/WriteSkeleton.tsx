'use client';

import { ChevronLeft } from 'lucide-react';
import { useSearchParams } from 'next/navigation';

import { isUuid } from '@/shared/lib/uuid';
import { HeaderSearchSkeleton } from '@/shared/ui/data/SearchField';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { PostSkeleton } from './PostSkeleton';
import styles from './write.module.css';

const ROWS = 4;

export function WriteSkeleton() {
  const asked = isUuid(useSearchParams().get('post'));

  return (
    <>
      <SiteHeader
        title="Write"
        back={
          asked && (
            <span className={styles.back} aria-hidden="true">
              <ChevronLeft />
            </span>
          )
        }
        actions={<SkeletonControl width="6.25rem" size="small" />}
      />
      <PageBody flush layout="workspace">
        <div
          className={styles.columns}
          data-fill
          data-asked={asked || undefined}
          aria-busy="true"
        >
          <div className={styles.list}>
            <div className={styles.listHead}>
              <HeaderSearchSkeleton />
              <SkeletonControl
                width="var(--layout-control-height-small)"
                size="small"
              />
            </div>
            <div className={styles.rows}>
              <div className={styles.week}>
                <SkeletonText width="4rem" size="meta" />
              </div>
              {Array.from({ length: ROWS }, (_, index) => (
                <div key={index} className={styles.row}>
                  <div className={styles.rowTop}>
                    <div className={styles.rowTopic}>
                      <SkeletonText width="9rem" size="small" />
                    </div>
                    <div className={styles.rowDay}>
                      <SkeletonText width="2rem" size="meta" />
                    </div>
                  </div>
                  <div className={styles.rowState}>
                    <SkeletonText width="4rem" size="meta" />
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className={styles.pane}>
            <PostSkeleton />
          </div>
        </div>
      </PageBody>
    </>
  );
}
