import styles from './Count.module.css';

const COUNT_CAP = 99;

export function Count({
  value,
  most = COUNT_CAP,
  highlight = false,
  title,
}: {
  value: number;
  most?: number;
  highlight?: boolean;
  title?: string;
}) {
  if (value <= 0) return null;

  return (
    <span
      className={styles.count}
      data-highlight={highlight || undefined}
      data-hint={title}
    >
      {value > most ? `${most}+` : value}
    </span>
  );
}
