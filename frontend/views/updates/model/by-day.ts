import type { Update } from '@/entities/update';
import { calendarDay, parseTimestamp } from '@/shared/lib/calendar';

export type UpdateDay = { day: string; at: number; updates: Update[] };

export function byDay(updates: Update[], timeZone: string): UpdateDay[] {
  const days: UpdateDay[] = [];
  for (const update of updates) {
    const sent = parseTimestamp(update.created_at);
    const day = calendarDay(sent, timeZone);
    const last = days.at(-1);
    if (last?.day === day) last.updates.push(update);
    else days.push({ day, at: sent.getTime(), updates: [update] });
  }
  return days;
}
