import { withSearchParams } from '@/shared/lib/search-param';

export function postHref(postId: string, isOwn: boolean): string {
  return withSearchParams('/write', {
    who: isOwn ? null : 'everyone',
    post: postId,
  });
}
