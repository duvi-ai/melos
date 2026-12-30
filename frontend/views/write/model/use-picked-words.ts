'use client';

import { useRouter, useSearchParams } from 'next/navigation';

import { withSearchParams } from '@/shared/lib/search-param';
import type { Quote } from './quote';
import type { SideTab } from './side-tab';
import type { Comments } from './use-comments';

export function usePickedWords(
  postId: string,
  tab: SideTab,
  { pick }: Comments,
) {
  const router = useRouter();
  const params = useSearchParams();

  return (quote: Quote | null) => {
    pick(quote);
    if (!quote || tab === 'comments') return;
    router.replace(
      withSearchParams(`/write?${params.toString()}`, {
        post: postId,
        tab: 'comments',
      }),
      { scroll: false },
    );
  };
}
