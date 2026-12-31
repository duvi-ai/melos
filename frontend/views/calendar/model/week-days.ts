import type { PostRow } from '@/entities/post';
import { shiftDays } from '@/shared/lib/date-range';

const WORK_DAYS = 5;

export type WeekDay = { day: string; posts: PostRow[] };

export function weekKeys(from: string): string[] {
  return Array.from({ length: 7 }, (_, index) => shiftDays(from, index));
}

export function weekDays(
  posts: PostRow[],
  { from, today, personId }: { from: string; today: string; personId: string },
): WeekDay[] {
  const isOther = ({ person }: PostRow) => Number(person.id !== personId);
  return weekKeys(from)
    .map((day) => ({
      day,
      posts: posts
        .filter((post) => post.day === day)
        .sort(
          (one, other) =>
            isOther(one) - isOther(other) ||
            one.created_at.localeCompare(other.created_at),
        ),
    }))
    .filter(
      ({ day, posts: planned }, index) =>
        index < WORK_DAYS || planned.length > 0 || day === today,
    );
}
