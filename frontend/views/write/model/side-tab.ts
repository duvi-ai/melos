import type { Post } from '@/entities/post';

export const SIDE_TABS = ['details', 'comments', 'history'] as const;

export type SideTab = (typeof SIDE_TABS)[number];

export function readSideTab(
  value: string | string[] | undefined,
  post: Post,
  personId: string,
): SideTab {
  const own = post.person.id === personId;
  const asked = SIDE_TABS.find((tab) => tab === value);
  if (asked && (own || asked !== 'history')) return asked;
  return own && !post.version ? 'details' : 'comments';
}
