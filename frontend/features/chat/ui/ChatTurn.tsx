import type { ReactNode } from 'react';

import { Markdown } from '@/shared/ui/data/Markdown';
import { Dots } from '@/shared/ui/status/Dots';
import { Thinking, type ThinkingPart } from '@/shared/ui/status/Thinking';
import { settleMarkdown } from '../model/settle-markdown';
import styles from './thread.module.css';

export function ChatTurn({
  role,
  content,
  writing,
  doing,
  thinking = [],
  seconds = 0,
  children,
}: {
  role: 'user' | 'agent';
  content: string;
  writing?: boolean;
  doing?: string | null;
  thinking?: ThinkingPart[];
  seconds?: number;
  children?: ReactNode;
}) {
  return (
    <div className={styles.turn} data-role={role}>
      {thinking.length > 0 && (
        <Thinking
          parts={thinking}
          active={Boolean(writing && !content)}
          seconds={seconds}
        />
      )}
      {role === 'user' ? (
        <div className={styles.bubble}>{content}</div>
      ) : (
        content && (
          <Markdown>{writing ? settleMarkdown(content) : content}</Markdown>
        )
      )}
      {writing && !content && thinking.length === 0 && (
        <span className={styles.typing}>
          <Dots />
          {doing}
        </span>
      )}
      {children}
    </div>
  );
}
