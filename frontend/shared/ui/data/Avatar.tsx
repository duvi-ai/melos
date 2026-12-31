import { firstLetter } from '@/shared/lib/first-letter';
import { Skeleton } from '../status/Skeleton';
import styles from './Avatar.module.css';

const COLORS = 12;

function colorOf(id: string): number {
  let sum = 0;
  for (const char of id) sum = (sum * 31 + char.charCodeAt(0)) % 9973;
  return (sum % COLORS) + 1;
}

export function Avatar({
  id,
  name,
  size,
}: {
  id: string;
  name: string;
  size?: 'small' | 'dot';
}) {
  return (
    <span
      className={styles.avatar}
      data-color={colorOf(id)}
      data-size={size}
      aria-hidden="true"
    >
      {size !== 'dot' && firstLetter(name)}
    </span>
  );
}

export function AvatarSkeleton() {
  return <Skeleton width="2rem" height="2rem" radius="var(--radius-round)" />;
}
