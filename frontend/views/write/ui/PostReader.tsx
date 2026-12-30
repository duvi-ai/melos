'use client';

import { useState } from 'react';

import { postPath, type Post } from '@/entities/post';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { coalesce } from '@/shared/lib/coalesce';
import { useWrite } from '@/shared/lib/use-write';
import { Button } from '@/shared/ui/action/Button';
import { PostCard } from './PostCard';
import styles from './write.module.css';

export function PostReader({
  organizationId,
  first,
  own,
}: {
  organizationId: string;
  first: Post;
  own: boolean;
}) {
  const path = postPath(organizationId, first.id);
  const [given, setGiven] = useState(first);
  const [post, setPost] = useState(first);
  const { pending, error, run } = useWrite();
  if (first !== given) {
    setGiven(first);
    setPost(first);
  }

  const [reload] = useState(() =>
    coalesce(async () => {
      try {
        setPost(await apiFetch<Post>(path));
      } catch {
        return;
      }
    }),
  );
  useSignal('post', (id) => {
    if (id === first.id) reload();
  });

  return (
    <>
      <h2 className={styles.topic}>{post.topic || 'No topic yet'}</h2>
      <PostCard post={post}>
        <p className={styles.text}>
          {post.version?.text || (
            <span className={styles.quiet}>Nothing written yet.</span>
          )}
        </p>
      </PostCard>
      {own && (
        <div className={styles.bar}>
          <p className={styles.status} role="status">
            {error ?? 'Deleted'}
          </p>
          <Button
            variant="primary"
            pending={pending}
            onClick={() =>
              void run(
                () => apiFetch(`${path}/recover`, { method: 'POST' }),
                'Unable to bring this post back. Try again.',
              )
            }
          >
            Bring back
          </Button>
        </div>
      )}
    </>
  );
}
