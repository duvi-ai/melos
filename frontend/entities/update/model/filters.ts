import { presetRange, todayKey } from '@/shared/lib/date-range';
import { SEARCH_PARAM, readSearchText } from '@/shared/lib/search-text';
import { isUuid } from '@/shared/lib/uuid';

export const UPDATE_DAYS = ['today', 'last-7', 'last-30', 'last-90'] as const;

type UpdateDays = (typeof UPDATE_DAYS)[number];

export type UpdateFilters = {
  query: string | null;
  featureId: string | null;
  personId: string | null;
  days: UpdateDays | null;
  from: string | null;
};

export function readUpdateFilters(
  search: Record<string, string | string[] | undefined>,
  timeZone: string,
): UpdateFilters {
  const { feature, person } = search;
  const days = UPDATE_DAYS.find((option) => option === search.days) ?? null;
  return {
    query: readSearchText(search[SEARCH_PARAM]),
    featureId: isUuid(feature) ? feature : null,
    personId: isUuid(person) ? person : null,
    days,
    from: days && presetRange(days, todayKey(timeZone)).from,
  };
}

export function isFiltered(filters: UpdateFilters): boolean {
  return Object.values(filters).some(Boolean);
}
