'use client';

import { postPath, topicOf, type Post } from '@/entities/post';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { Button } from '@/shared/ui/action/Button';
import { PostCard } from './PostCard';
import { PostFrame } from './PostFrame';
import styles from './write.module.css';

export function DeletedPost({
  organizationId,
  post,
  onChanged,
}: {
  organizationId: string;
  post: Post;
  onChanged: (post: Post) => void;
}) {
  const { pending, error, run } = useRequest();

  async function bringBack() {
    const result = await run(
      () =>
        apiFetch<Post>(`${postPath(organizationId, post.id)}/recover`, {
          method: 'POST',
        }),
      'Unable to bring this post back. Try again.',
    );
    if (result.ok) onChanged(result.value);
  }

  return (
    <PostFrame head={<h2 className={styles.topic}>{topicOf(post)}</h2>}>
      <PostCard post={post}>
        <p className={styles.text}>
          {post.version?.text || (
            <span className={styles.quiet}>Nothing written yet.</span>
          )}
        </p>
      </PostCard>
      <div className={styles.bar}>
        <p className={styles.status} role="status">
          {error ?? 'Deleted'}
        </p>
        <Button
          variant="primary"
          pending={pending}
          onClick={() => void bringBack()}
        >
          Bring back
        </Button>
      </div>
    </PostFrame>
  );
}
