'use client';

import { postPath, type Post } from '@/entities/post';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Button } from '@/shared/ui/action/Button';
import { PostCard } from './PostCard';
import styles from './write.module.css';

export function DeletedPost({
  organizationId,
  post,
}: {
  organizationId: string;
  post: Post;
}) {
  const { pending, error, run } = useWrite();

  function bringBack() {
    void run(
      () =>
        apiFetch(`${postPath(organizationId, post.id)}/recover`, {
          method: 'POST',
        }),
      'Unable to bring this post back. Try again.',
    );
  }

  return (
    <div className={styles.main}>
      <div className={styles.post}>
        <h2 className={styles.topic}>{post.topic || 'No topic yet'}</h2>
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
          <Button variant="primary" pending={pending} onClick={bringBack}>
            Bring back
          </Button>
        </div>
      </div>
    </div>
  );
}
