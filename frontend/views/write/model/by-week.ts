import type { PostRow } from '@/entities/post';
import { startOfWeek, weekLabel } from '@/shared/lib/date-range';

export type PostWeek = { start: string; label: string; posts: PostRow[] };

export function byWeek(posts: PostRow[], today: string): PostWeek[] {
  const weeks: PostWeek[] = [];
  const planned = posts
    .flatMap((post) => (post.day ? [{ post, day: post.day }] : []))
    .sort((one, other) => one.day.localeCompare(other.day));
  for (const { post, day } of planned) {
    const start = startOfWeek(day);
    const last = weeks.at(-1);
    if (last?.start === start) last.posts.push(post);
    else weeks.push({ start, label: weekLabel(start, today), posts: [post] });
  }
  return weeks;
}
