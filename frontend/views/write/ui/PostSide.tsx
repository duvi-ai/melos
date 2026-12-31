'use client';

import { useSearchParams } from 'next/navigation';

import type { HistoryPage, Post } from '@/entities/post';
import { withSearchParams } from '@/shared/lib/search-param';
import { ListMore } from '@/shared/ui/data/ListMore';
import { Tabs } from '@/shared/ui/layout/Tabs';
import { SIDE_TABS, type SideTab } from '../model/side-tab';
import type { Comments } from '../model/use-comments';
import { useHistory } from '../model/use-history';
import { CommentList } from './CommentList';
import { PostDetails } from './PostDetails';
import { PostHistory, type SeenSave } from './PostHistory';
import styles from './side.module.css';

const LABELS: Record<SideTab, string> = {
  details: 'Details',
  comments: 'Comments',
  history: 'History',
};

export function PostSide({
  organizationId,
  personId,
  post,
  text,
  today,
  tab,
  comments,
  history,
  seenId = null,
  onSelect,
  onMove = null,
  onSee,
}: {
  organizationId: string;
  personId: string;
  post: Post;
  text: string;
  today: string;
  tab: SideTab;
  comments: Comments;
  history: HistoryPage | null;
  seenId?: string | null;
  onSelect: (threadId: string) => void;
  onMove?: ((day: string) => Promise<void>) | null;
  onSee?: (seen: SeenSave | null) => void;
}) {
  const params = useSearchParams();
  const own = post.person.id === personId;
  const past = useHistory(
    organizationId,
    post.id,
    history,
    own,
    tab === 'history',
  );
  const open = comments.threads.filter(({ done_at }) => !done_at).length;

  return (
    <aside className={styles.side} aria-label="About this post">
      <Tabs
        label="About this post"
        placement="pane"
        current={tab}
        tabs={SIDE_TABS.filter((key) => own || key !== 'history').map(
          (key) => ({
            key,
            label: LABELS[key],
            count: key === 'comments' ? open : undefined,
            href: withSearchParams(`/write?${params.toString()}`, {
              post: post.id,
              tab: key,
            }),
          }),
        )}
      />
      {tab === 'details' && (
        <PostDetails post={post} today={today} onMove={onMove} />
      )}
      {tab === 'comments' && (
        <CommentList
          personId={personId}
          own={own}
          text={text}
          versionNumber={post.version?.number ?? null}
          comments={comments}
          onSelect={onSelect}
        />
      )}
      {tab === 'history' && past.page && onSee && (
        <PostHistory
          organizationId={organizationId}
          postId={post.id}
          person={post.person}
          first={past.page}
          seenId={seenId}
          onSee={onSee}
        />
      )}
      {tab === 'history' && !past.page && (
        <div className={styles.body}>
          <ListMore
            more
            pending={!past.failed}
            error={past.failed ? 'Unable to load the history.' : null}
            onMore={past.retry}
          />
        </div>
      )}
    </aside>
  );
}
