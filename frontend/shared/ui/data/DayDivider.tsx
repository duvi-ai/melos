import styles from './DayDivider.module.css';
import { DayLabel } from './DayLabel';

export function DayDivider({ at }: { at: number }) {
  return (
    <p className={styles.divider}>
      <DayLabel at={at} />
    </p>
  );
}
