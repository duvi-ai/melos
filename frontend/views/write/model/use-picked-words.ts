'use client';

import { replaceSearchParams } from '@/shared/lib/search-param';
import type { Quote } from './quote';
import type { SideTab } from './side-tab';
import type { Comments } from './use-comments';

export function usePickedWords(
  postId: string,
  tab: SideTab,
  { pick }: Comments,
) {
  return (quote: Quote | null) => {
    pick(quote);
    if (!quote || tab === 'comments') return;
    replaceSearchParams({ post: postId, tab: 'comments' });
  };
}
