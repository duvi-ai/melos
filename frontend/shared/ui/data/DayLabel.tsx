'use client';

import { dayLabel, dayOf, zonedTime } from '@/shared/lib/calendar';
import {
  RELATIVE_TICK_MS,
  useClock,
  useDisplayTimeZone,
} from '@/shared/lib/use-clock';

export function DayLabel({ at }: { at: number }) {
  const now = useClock(RELATIVE_TICK_MS);
  const zone = useDisplayTimeZone();
  const time = zonedTime(new Date(at), zone);
  const today = now === null ? null : zonedTime(new Date(now), zone);

  return <time dateTime={dayOf(time)}>{dayLabel(time, today)}</time>;
}
