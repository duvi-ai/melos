import type { ReactNode } from 'react';

import { Markdown } from '@/shared/ui/data/Markdown';
import { settleMarkdown } from '../model/settle-markdown';
import styles from './thread.module.css';

export function ChatTurn({
  role,
  content,
  writing,
  doing,
  children,
}: {
  role: 'user' | 'agent';
  content: string;
  writing?: boolean;
  doing?: string | null;
  children?: ReactNode;
}) {
  return (
    <div className={styles.turn} data-role={role}>
      {role === 'user' ? (
        <div className={styles.bubble}>{content}</div>
      ) : (
        content && (
          <Markdown>{writing ? settleMarkdown(content) : content}</Markdown>
        )
      )}
      {writing && !content && (
        <span className={styles.typing}>
          <span aria-hidden="true" className={styles.dots}>
            <i />
            <i />
            <i />
          </span>
          {doing}
        </span>
      )}
      {children}
    </div>
  );
}
