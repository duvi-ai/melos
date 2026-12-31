import {
  calendarDay,
  dateLabel,
  dayLabel,
  startOfDay,
  zonedTime,
} from './calendar';

export type DateRange = {
  from: string;
  to: string;
};

type RangeGranularity = 'hour' | 'day' | 'week' | 'month';

export const DATE_RANGE_PRESETS = [
  'today',
  'last-7',
  'last-30',
  'this-month',
  'last-month',
  'last-90',
  'this-year',
] as const;

type DateRangePreset = (typeof DATE_RANGE_PRESETS)[number];

export const DATE_RANGE_PRESET_LABELS: Record<DateRangePreset, string> = {
  today: 'Today',
  'last-7': 'Last 7 days',
  'last-30': 'Last 30 days',
  'this-month': 'This month',
  'last-month': 'Last month',
  'last-90': 'Last 90 days',
  'this-year': 'This year',
};

export const DATE_RANGE_PRESET_SHORT_LABELS: Record<DateRangePreset, string> = {
  today: 'Today',
  'last-7': '7 days',
  'last-30': '30 days',
  'this-month': 'This month',
  'last-month': 'Last month',
  'last-90': '90 days',
  'this-year': 'This year',
};

const DEFAULT_DATE_RANGE_PRESET: DateRangePreset = 'last-30';

export const MAX_RANGE_DAYS = 730;

const DAY_MS = 86_400_000;
const DAILY_MAX_DAYS = 90;
const DAY_KEY = /^\d{4}-\d{2}-\d{2}$/;

type Raw = string | string[] | undefined | null;

function one(value: Raw): string | null {
  return typeof value === 'string' ? value : null;
}

function keyOf(time: number): string {
  return new Date(time).toISOString().slice(0, 10);
}

function timeOf(key: string): number {
  return Date.parse(`${key}T00:00:00.000Z`);
}

export function isDayKey(value: unknown): value is string {
  return (
    typeof value === 'string' &&
    DAY_KEY.test(value) &&
    keyOf(timeOf(value)) === value
  );
}

export function todayKey(timeZone: string, now: Date = new Date()): string {
  return calendarDay(now, timeZone);
}

export function shiftDays(key: string, days: number): string {
  return keyOf(timeOf(key) + days * DAY_MS);
}

export function startOfWeek(key: string): string {
  return shiftDays(key, -((dateOfKey(key).getUTCDay() + 6) % 7));
}

function lastDays(today: string, days: number): DateRange {
  return { from: shiftDays(today, 1 - days), to: today };
}

export function presetRange(preset: DateRangePreset, today: string): DateRange {
  const [year, month] = today.split('-');
  switch (preset) {
    case 'today':
      return { from: today, to: today };
    case 'last-7':
      return lastDays(today, 7);
    case 'last-30':
      return lastDays(today, 30);
    case 'this-month':
      return { from: `${year}-${month}-01`, to: today };
    case 'last-month': {
      const end = shiftDays(`${year}-${month}-01`, -1);
      return { from: `${end.slice(0, 7)}-01`, to: end };
    }
    case 'last-90':
      return lastDays(today, 90);
    case 'this-year':
      return { from: `${year}-01-01`, to: today };
  }
}

export function widestRange(today: string): DateRange {
  return lastDays(today, MAX_RANGE_DAYS);
}

export function rangeDays({ from, to }: DateRange): number {
  return Math.round((timeOf(to) - timeOf(from)) / DAY_MS) + 1;
}

export function trailingRange(range: DateRange, days: number): DateRange {
  return rangeDays(range) <= days
    ? range
    : { from: shiftDays(range.to, 1 - days), to: range.to };
}

function isValidRange(range: DateRange, today: string): boolean {
  return (
    isDayKey(range.from) &&
    isDayKey(range.to) &&
    range.from <= range.to &&
    range.to <= today &&
    rangeDays(range) <= MAX_RANGE_DAYS
  );
}

export function readDateRange(
  search: { from?: Raw; to?: Raw },
  today: string,
): DateRange {
  const from = one(search.from);
  const to = one(search.to);
  if (from && to) {
    const range = { from, to };
    if (isValidRange(range, today)) return range;
  }

  return presetRange(DEFAULT_DATE_RANGE_PRESET, today);
}

export function matchingPreset(
  range: DateRange,
  today: string,
): DateRangePreset | null {
  return (
    DATE_RANGE_PRESETS.find((preset) => {
      const candidate = presetRange(preset, today);
      return candidate.from === range.from && candidate.to === range.to;
    }) ?? null
  );
}

function dayLabelOf(key: string): string {
  return dateLabel(zonedTime(new Date(timeOf(key)), 'UTC'));
}

export function longDayLabel(key: string): string {
  return dateOfKey(key).toLocaleDateString('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  });
}

export function shortDayLabel(key: string, today: string): string {
  return dayLabel(
    zonedTime(dateOfKey(key), 'UTC'),
    zonedTime(dateOfKey(today), 'UTC'),
  );
}

export function spanLabel({ from, to }: DateRange): string {
  if (from === to) return dayLabelOf(from);
  const [start, end] = [dayLabelOf(from), dayLabelOf(to)];
  const isSame = (characters: number) =>
    from.slice(0, characters) === to.slice(0, characters);
  const words = isSame(7) ? 1 : isSame(4) ? 2 : 3;
  return `${start.split(' ').slice(0, words).join(' ')} to ${end}`;
}

export function weekLabel(start: string, today: string): string {
  const current = startOfWeek(today);
  if (start === current) return 'This week';
  if (start === shiftDays(current, 7)) return 'Next week';
  if (start === shiftDays(current, -7)) return 'Last week';
  return shortRangeLabel({ from: start, to: shiftDays(start, 6) }, today);
}

export function dayInWeekLabel(key: string, today: string): string {
  const date = dateOfKey(key);
  const name = (style: Intl.DateTimeFormatOptions) =>
    date.toLocaleDateString('en-GB', { ...style, timeZone: 'UTC' });
  return `${key === today ? 'Today' : name({ weekday: 'long' })}, ${name({ day: 'numeric', month: 'short' })}`;
}

export function rangeLabel(range: DateRange, today: string): string {
  const preset = matchingPreset(range, today);
  return preset ? DATE_RANGE_PRESET_LABELS[preset] : spanLabel(range);
}

export function shortRangeLabel(range: DateRange, today: string): string {
  const preset = matchingPreset(range, today);
  if (preset) return DATE_RANGE_PRESET_SHORT_LABELS[preset];
  const label = spanLabel(range);
  const year = ` ${today.slice(0, 4)}`;
  return range.to.slice(0, 4) === today.slice(0, 4) && label.endsWith(year)
    ? label.slice(0, -year.length)
    : label;
}

export function rangeWindow(
  { from, to }: DateRange,
  timeZone: string,
  now: Date = new Date(),
): { from: string; to: string } {
  const end = Math.min(
    startOfDay(shiftDays(to, 1), timeZone).getTime() - 1,
    now.getTime(),
  );
  return {
    from: startOfDay(from, timeZone).toISOString(),
    to: new Date(end).toISOString(),
  };
}

export function rangeGranularity(
  range: DateRange,
  { hourly = false }: { hourly?: boolean } = {},
): RangeGranularity {
  const days = rangeDays(range);
  if (hourly && days === 1) return 'hour';
  return days <= DAILY_MAX_DAYS ? 'day' : 'month';
}

export function rangeTrend(
  range: DateRange,
): Exclude<RangeGranularity, 'hour'> {
  const days = rangeDays(range);
  if (days <= 7) return 'day';
  return days <= DAILY_MAX_DAYS ? 'week' : 'month';
}

export function dateOfKey(key: string): Date {
  return new Date(timeOf(key));
}

export function keyOfDate(date: Date): string {
  return keyOf(
    Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()),
  );
}
