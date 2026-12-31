import {
  shiftDays,
  startOfWeek,
  type DateRange,
} from '@/shared/lib/date-range';
import { SEARCH_PARAM, readSearchText } from '@/shared/lib/search-text';

const DAYS_BACK = 7;
const DAYS_SHOWN = 42;

const POST_SHOWS = ['all', 'deleted'] as const;

export type PostFilters = {
  query: string | null;
  personId: string | null;
  teamId: string | null;
  show: (typeof POST_SHOWS)[number] | null;
  days: DateRange | null;
};

export function readPostFilters(
  search: Record<string, string | string[] | undefined>,
  personId: string,
  today: string,
): PostFilters {
  const query = readSearchText(search[SEARCH_PARAM]);
  const show = POST_SHOWS.find((option) => option === search.show) ?? null;
  const from = shiftDays(startOfWeek(today), -DAYS_BACK);
  return {
    query,
    personId: search.who === 'everyone' ? null : personId,
    teamId: null,
    show,
    days: query || show ? null : { from, to: shiftDays(from, DAYS_SHOWN - 1) },
  };
}
