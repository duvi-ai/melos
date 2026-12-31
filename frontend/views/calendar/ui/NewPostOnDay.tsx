'use client';

import { Plus } from 'lucide-react';
import { useRouter } from 'next/navigation';

import { postHref, startPost } from '@/entities/post';
import { withSearchParams } from '@/shared/lib/search-param';
import { useRequest } from '@/shared/lib/use-request';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import styles from './calendar.module.css';

export function NewPostOnDay({
  organizationId,
  day,
}: {
  organizationId: string;
  day: string;
}) {
  const router = useRouter();
  const { pending, error, run } = useRequest();

  async function start() {
    const result = await run(
      () => startPost(organizationId, { day }),
      'Unable to start a post. Try again.',
    );
    if (result.ok)
      router.push(
        withSearchParams(postHref(result.value.id, true), { tab: 'details' }),
      );
  }

  return (
    <>
      <PanelButton
        variant="quiet"
        size="small"
        pending={pending}
        onClick={() => void start()}
      >
        <Plus aria-hidden="true" />
        New post
      </PanelButton>
      {error && (
        <p className={styles.failed} role="alert">
          {error}
        </p>
      )}
    </>
  );
}
