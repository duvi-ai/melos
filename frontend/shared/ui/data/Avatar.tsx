import { firstLetter } from '@/shared/lib/first-letter';
import styles from './Avatar.module.css';

const COLORS = 12;

function colorOf(id: string): number {
  let sum = 0;
  for (const char of id) sum = (sum * 31 + char.charCodeAt(0)) % 9973;
  return (sum % COLORS) + 1;
}

export function Avatar({ id, name }: { id: string; name: string }) {
  return (
    <span className={styles.avatar} data-color={colorOf(id)} aria-hidden="true">
      {firstLetter(name)}
    </span>
  );
}
