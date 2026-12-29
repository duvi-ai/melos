'use client';

import { dayLabel, dayOf, zonedTime } from '@/shared/lib/calendar';
import {
  RELATIVE_TICK_MS,
  useClock,
  useDisplayTimeZone,
} from '@/shared/lib/use-clock';
import styles from './DayDivider.module.css';

export function DayDivider({ at }: { at: number }) {
  const now = useClock(RELATIVE_TICK_MS);
  const zone = useDisplayTimeZone();
  const time = zonedTime(new Date(at), zone);
  const today = now === null ? null : zonedTime(new Date(now), zone);

  return (
    <p className={styles.divider}>
      <time dateTime={dayOf(time)}>{dayLabel(time, today)}</time>
    </p>
  );
}
