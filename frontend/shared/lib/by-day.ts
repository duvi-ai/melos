import { calendarDay, parseTimestamp } from './calendar';

export type DayGroup<Item> = { day: string; at: number; items: Item[] };

export function byDay<Item extends { created_at: string }>(
  items: Item[],
  timeZone: string,
): DayGroup<Item>[] {
  const days: DayGroup<Item>[] = [];
  for (const item of items) {
    const made = parseTimestamp(item.created_at);
    const day = calendarDay(made, timeZone);
    const last = days.at(-1);
    if (last?.day === day) last.items.push(item);
    else days.push({ day, at: made.getTime(), items: [item] });
  }
  return days;
}
