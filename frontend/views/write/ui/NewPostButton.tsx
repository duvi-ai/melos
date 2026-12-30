'use client';

import { Plus } from 'lucide-react';

import type { Post } from '@/entities/post';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import styles from './write.module.css';

export function NewPostButton({
  organizationId,
  today,
  onStarted,
}: {
  organizationId: string;
  today: string;
  onStarted: (post: Post) => void;
}) {
  const { pending, error, run } = useRequest();

  async function start() {
    const result = await run(
      () =>
        apiFetch<Post>(`/organizations/${organizationId}/posts`, {
          method: 'POST',
          body: JSON.stringify({ day: today }),
        }),
      'Unable to start a post. Try again.',
    );
    if (result.ok) onStarted(result.value);
  }

  return (
    <>
      {error && (
        <span className={styles.failed} role="alert">
          {error}
        </span>
      )}
      <PanelButton
        variant="primary"
        size="small"
        pending={pending}
        onClick={() => void start()}
      >
        <Plus aria-hidden="true" />
        New post
      </PanelButton>
    </>
  );
}
