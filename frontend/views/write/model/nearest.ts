import type { PostRow } from '@/entities/post';

export function nearest(posts: PostRow[], today: string): string | null {
  const next = posts.find(({ day }) => day && day >= today) ?? posts.at(-1);
  return next?.id ?? null;
}
