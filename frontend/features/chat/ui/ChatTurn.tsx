import { Markdown } from '@/shared/ui/data/Markdown';
import styles from './thread.module.css';

export function ChatTurn({
  role,
  content,
  writing,
}: {
  role: 'user' | 'agent';
  content: string;
  writing?: boolean;
}) {
  return (
    <div className={styles.turn} data-role={role}>
      {role === 'user' ? (
        <div className={styles.bubble}>{content}</div>
      ) : (
        content && <Markdown>{content}</Markdown>
      )}
      {writing && (
        <span aria-hidden="true" className={styles.typing}>
          <i />
          <i />
          <i />
        </span>
      )}
    </div>
  );
}
