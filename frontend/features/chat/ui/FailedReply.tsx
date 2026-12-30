import styles from './thread.module.css';

export function FailedReply({
  pending,
  onRetry,
}: {
  pending: boolean;
  onRetry: () => void;
}) {
  return (
    <p className={styles.failed}>
      Unable to reply.{' '}
      <button type="button" disabled={pending} onClick={onRetry}>
        Try again
      </button>
    </p>
  );
}
