'use client';

import { ArrowUp, Check } from 'lucide-react';
import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react';

import { MOST_COMMENT_CHARACTERS } from '@/entities/comment';
import { isSendKey } from '@/shared/lib/send-key';
import { useAutosize } from '@/shared/lib/use-autosize';
import styles from './comments.module.css';

export function CommentField({
  label,
  first,
  quote,
  saves,
  pending,
  onType,
  onSend,
  onCancel,
}: {
  label: string;
  first: string;
  quote?: string;
  saves?: boolean;
  pending: boolean;
  onType?: (text: string) => void;
  onSend: (text: string) => Promise<boolean>;
  onCancel?: () => void;
}) {
  const [text, setText] = useState(first);
  const field = useRef<HTMLTextAreaElement>(null);
  const takesFocus = useRef(saves);
  useAutosize(field, text);

  useEffect(() => {
    const input = field.current;
    if (!input || !takesFocus.current) return;
    takesFocus.current = false;
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }, []);

  function type(next: string) {
    setText(next);
    onType?.(next);
  }

  async function send() {
    const content = text.trim();
    if (!content || pending) return;
    if (await onSend(content)) type('');
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void send();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Escape' && onCancel) onCancel();
    if (!isSendKey(event.nativeEvent)) return;
    event.preventDefault();
    void send();
  }

  return (
    <form
      className={styles.field}
      data-saves={saves || undefined}
      onSubmit={onSubmit}
    >
      {quote && <q className={styles.quote}>{quote}</q>}
      <textarea
        ref={field}
        rows={1}
        aria-label={label}
        placeholder={label}
        maxLength={MOST_COMMENT_CHARACTERS}
        value={text}
        readOnly={pending}
        onChange={(event) => type(event.target.value)}
        onKeyDown={onKeyDown}
      />
      <button
        type="submit"
        disabled={pending || !text.trim()}
        aria-busy={pending || undefined}
        aria-label={saves ? 'Save' : 'Send'}
        title={saves ? 'Save' : 'Send'}
      >
        {saves ? <Check aria-hidden="true" /> : <ArrowUp aria-hidden="true" />}
      </button>
    </form>
  );
}
