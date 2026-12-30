'use client';

import { SquarePen } from 'lucide-react';
import { useRouter } from 'next/navigation';

import { startPost, topicOf } from '@/entities/post';
import type { Update } from '@/entities/update';
import { useRequest } from '@/shared/lib/use-request';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import styles from './updates.module.css';

export function PostLink({
  organizationId,
  update,
  today,
  place,
}: {
  organizationId: string;
  update: Update;
  today: string;
  place: 'feed' | 'map';
}) {
  const router = useRouter();
  const { pending, error, run } = useRequest();
  const inFeed = place === 'feed';
  const variant = inFeed ? 'quiet' : 'secondary';

  async function write() {
    const result = await run(
      () => startPost(organizationId, { day: today, updateIds: [update.id] }),
      'Unable to start a post. Try again.',
    );
    if (result.ok) router.push(`/write?post=${result.value.id}&tab=details`);
  }

  if (update.posts.length > 0)
    return update.posts.slice(0, inFeed ? undefined : 1).map((post) => (
      <PanelButton
        key={post.id}
        variant={variant}
        size="small"
        href={`/write?post=${post.id}`}
      >
        {inFeed && <SquarePen aria-hidden="true" />}
        <span className={styles.postTopic}>
          {inFeed ? topicOf(post) : 'Open post'}
        </span>
      </PanelButton>
    ));

  return (
    <>
      <PanelButton
        variant={variant}
        size="small"
        pending={pending}
        onClick={() => void write()}
      >
        {inFeed && <SquarePen aria-hidden="true" />}
        Write a post
      </PanelButton>
      {error && (
        <span className={styles.failed} role="alert">
          {error}
        </span>
      )}
    </>
  );
}
