import { Button } from '@/shared/ui/action/Button';
import { DateTime } from '@/shared/ui/data/DateTime';
import type { SeenSave } from './PostHistory';
import styles from './write.module.css';

export function SeenSaveBar({
  seen: { save, before },
  pending,
  onRestore,
}: {
  seen: SeenSave;
  pending: boolean;
  onRestore: (() => void) | null;
}) {
  return (
    <div className={styles.bar}>
      <p className={styles.status} role="status">
        <DateTime value={save.created_at} withTime />
        {before && '. What changed is marked.'}
      </p>
      {onRestore && (
        <Button variant="primary" pending={pending} onClick={onRestore}>
          Restore
        </Button>
      )}
    </div>
  );
}
