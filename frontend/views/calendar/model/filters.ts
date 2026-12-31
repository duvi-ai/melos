import type { PostFilters } from '@/entities/post';
import {
  isDayKey,
  shiftDays,
  startOfWeek,
  type DateRange,
} from '@/shared/lib/date-range';
import { isUuid } from '@/shared/lib/uuid';

export type WeekFilters = PostFilters & { days: DateRange };

export function readWeek(week: unknown, today: string): DateRange {
  const from = startOfWeek(isDayKey(week) ? week : today);
  return { from, to: shiftDays(from, 6) };
}

export function readWeekFilters(
  { week, person, team }: Record<string, string | string[] | undefined>,
  today: string,
): WeekFilters {
  return {
    query: null,
    personId: isUuid(person) ? person : null,
    teamId: isUuid(team) ? team : null,
    show: null,
    days: readWeek(week, today),
  };
}
