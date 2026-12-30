import { MELOS_BODY } from './melos-shape';
import styles from './MelosFace.module.css';

export function MelosFace() {
  return (
    <svg className={styles.face} viewBox="6 6 88 88" aria-hidden="true">
      <path className={styles.body} d={MELOS_BODY} />
      <ellipse className={styles.eye} cx="34.5" cy="42.3" rx="5.1" ry="7.7" />
      <ellipse className={styles.eye} cx="65.5" cy="42.3" rx="5.1" ry="7.7" />
      <path className={styles.smile} d="M42 50.4A8.8 8.8 0 0 0 58 50.4" />
    </svg>
  );
}
