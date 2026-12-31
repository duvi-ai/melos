import { AvatarSkeleton } from '@/shared/ui/data/Avatar';
import { TabsSkeleton } from '@/shared/ui/layout/Tabs';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PostFrame } from './PostFrame';
import side from './side.module.css';
import styles from './write.module.css';

const LINES = ['90%', '96%', '72%', '94%', '48%'];

export function PostSkeleton() {
  return (
    <>
      <PostFrame head={<SkeletonText width="14rem" size="heading" />}>
        <div className={styles.card} aria-busy="true">
          <div className={styles.author}>
            <AvatarSkeleton />
            <SkeletonText width="7rem" size="small" />
          </div>
          {LINES.map((width) => (
            <SkeletonText key={width} width={width} />
          ))}
        </div>
      </PostFrame>
      <div className={side.side}>
        <TabsSkeleton label="About this post" tabs={2} placement="pane" />
        <div className={side.body}>
          <SkeletonText width="9rem" size="small" />
        </div>
      </div>
    </>
  );
}
