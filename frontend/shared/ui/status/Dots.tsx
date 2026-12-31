import styles from './Dots.module.css';

export function Dots() {
  return (
    <span aria-hidden="true" className={styles.dots}>
      <i />
      <i />
      <i />
    </span>
  );
}
