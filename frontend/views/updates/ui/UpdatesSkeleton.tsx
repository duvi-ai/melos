'use client';

import { ChevronLeft } from 'lucide-react';
import { useSearchParams } from 'next/navigation';

import { isUuid } from '@/shared/lib/uuid';
import { IconButton } from '@/shared/ui/action/IconButton';
import { AvatarSkeleton } from '@/shared/ui/data/Avatar';
import { HeaderSearchSkeleton } from '@/shared/ui/data/SearchField';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import map from './map.module.css';
import styles from './updates.module.css';

const ROWS = 8;
const DETAIL = ['96%', '88%', '54%'];

function MapSkeleton() {
  return (
    <div className={map.area}>
      <div className={map.page}>
        <div className={map.card}>
          <div className={map.sender}>
            <AvatarSkeleton />
            <div>
              <SkeletonText width="7rem" size="small" />
              <SkeletonText width="4rem" size="meta" />
            </div>
          </div>
          <SkeletonText width="80%" size="heading" />
          <div>
            {DETAIL.map((width) => (
              <SkeletonText key={width} width={width} size="small" />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function FeedSkeleton() {
  return (
    <div className={styles.feed}>
      <div className={styles.column}>
        <section>
          <div className={styles.day}>
            <SkeletonText width="4rem" size="small" />
          </div>
          <div className={styles.rows}>
            {Array.from({ length: ROWS }, (_, index) => (
              <div key={index} className={styles.item}>
                <div className={styles.row}>
                  <AvatarSkeleton />
                  <div className={styles.main}>
                    <SkeletonText width="9rem" size="small" />
                    <SkeletonText width="70%" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

export function UpdatesSkeleton() {
  const opening = isUuid(useSearchParams().get('open'));

  return (
    <>
      {opening ? (
        <SiteHeader
          title="Updates"
          back={
            <IconButton label="Back" disabled>
              <ChevronLeft aria-hidden="true" />
            </IconButton>
          }
          actions={<SkeletonControl width="5.5rem" size="small" />}
        />
      ) : (
        <SiteHeader
          title="Updates"
          actions={
            <>
              <HeaderSearchSkeleton />
              <SkeletonControl
                width="var(--layout-control-height-small)"
                size="small"
              />
            </>
          }
        />
      )}
      <PageBody flush layout="workspace">
        <div className={styles.views} data-fill aria-busy="true">
          {opening ? <MapSkeleton /> : <FeedSkeleton />}
        </div>
      </PageBody>
    </>
  );
}
