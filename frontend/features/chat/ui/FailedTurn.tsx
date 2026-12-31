import styles from './thread.module.css';

export function FailedTurn({
  text,
  pending = false,
  onRetry,
}: {
  text: string;
  pending?: boolean;
  onRetry: () => void;
}) {
  return (
    <p className={styles.failed}>
      {text}{' '}
      <button type="button" disabled={pending} onClick={onRetry}>
        Try again
      </button>
    </p>
  );
}
