import type { PostRow } from '@/entities/post';
import { shiftDays, spanLabel, startOfWeek } from '@/shared/lib/date-range';

export type PostWeek = { start: string; label: string; posts: PostRow[] };

function weekLabel(start: string, today: string): string {
  const current = startOfWeek(today);
  if (start === current) return 'This week';
  if (start === shiftDays(current, 7)) return 'Next week';
  if (start === shiftDays(current, -7)) return 'Last week';
  return spanLabel({ from: start, to: shiftDays(start, 6) });
}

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
