'use client';

import { ChevronLeft } from 'lucide-react';
import { useSearchParams } from 'next/navigation';

import { isUuid } from '@/shared/lib/uuid';
import { AvatarSkeleton } from '@/shared/ui/data/Avatar';
import { TabsSkeleton } from '@/shared/ui/layout/Tabs';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import side from './side.module.css';
import styles from './write.module.css';

const ROWS = 4;
const LINES = ['90%', '96%', '72%', '94%', '48%'];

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
            <div className={styles.filters}>
              <SkeletonControl />
              <SkeletonControl />
            </div>
            <div className={styles.week}>
              <SkeletonText width="4rem" size="meta" />
            </div>
            {Array.from({ length: ROWS }, (_, index) => (
              <div key={index} className={styles.row}>
                <div>
                  <SkeletonText width="1.75rem" size="meta" />
                  <SkeletonText width="1.25rem" />
                </div>
                <div className={styles.rowMain}>
                  <SkeletonText width="9rem" size="small" />
                  <SkeletonText width="4rem" size="meta" />
                </div>
              </div>
            ))}
          </div>
          <div className={styles.pane}>
            <div className={styles.main}>
              <div className={styles.post}>
                <div className={styles.top}>
                  <div className={styles.topic}>
                    <SkeletonText width="14rem" size="heading" />
                  </div>
                  <SkeletonControl
                    width="var(--layout-control-height-small)"
                    size="small"
                  />
                </div>
                <div className={styles.card}>
                  <div className={styles.author}>
                    <AvatarSkeleton />
                    <SkeletonText width="7rem" size="small" />
                  </div>
                  {LINES.map((width) => (
                    <SkeletonText key={width} width={width} />
                  ))}
                </div>
              </div>
            </div>
            <div className={side.side}>
              <div className={side.tabs}>
                <TabsSkeleton
                  label="About this post"
                  tabs={2}
                  placement="pane"
                />
              </div>
              <div className={side.body}>
                <div className={side.property}>
                  <SkeletonText width="2rem" size="small" />
                  <SkeletonText width="5rem" size="small" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </PageBody>
    </>
  );
}
