'use client';

import { ArrowUp } from 'lucide-react';
import {
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
  type ReactNode,
} from 'react';

import { isSendKey } from '@/shared/lib/send-key';
import { useAutosize } from '@/shared/lib/use-autosize';
import styles from './chat.module.css';

export function Composer({
  disabled,
  onSend,
  focus,
  status,
}: {
  disabled: boolean;
  onSend?: (content: string) => Promise<boolean>;
  focus?: boolean;
  status?: ReactNode;
}) {
  const hintId = useId();
  const [value, setValue] = useState('');
  const [sending, setSending] = useState(false);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const locked = disabled || !onSend;

  useAutosize(inputRef, value);

  useEffect(() => {
    if (focus && !locked) inputRef.current?.focus();
  }, [focus, locked]);

  async function submit() {
    const content = value.trim();
    if (!content || locked || sending) return;
    setSending(true);
    const sent = await onSend(content);
    setSending(false);
    if (sent) setValue('');
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void submit();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (isSendKey(event.nativeEvent)) {
      event.preventDefault();
      void submit();
    }
  }

  return (
    <form className={styles.composer} onSubmit={onSubmit}>
      {status}
      <div className={styles.composerSurface}>
        <textarea
          ref={inputRef}
          className={styles.input}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask for a post or a change"
          rows={1}
          disabled={locked}
          readOnly={sending}
          aria-label="Message"
          aria-describedby={hintId}
        />
        <span id={hintId} className={styles.composerHint}>
          Shift + Enter for a new line
        </span>
        <button
          className={styles.send}
          type="submit"
          disabled={locked || sending || !value.trim()}
          aria-busy={sending || undefined}
          aria-label="Send"
        >
          <ArrowUp size={16} />
        </button>
      </div>
    </form>
  );
}
