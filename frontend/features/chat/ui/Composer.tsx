'use client';

import { ArrowUp } from 'lucide-react';
import {
  useId,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react';

import { isSendKey } from '@/shared/lib/send-key';
import { overLimit } from '@/shared/lib/text-limit';
import { useAutosize } from '@/shared/lib/use-autosize';
import styles from './chat.module.css';

export function Composer({
  about,
  most,
  error,
  onSend,
}: {
  about: string | null;
  most: number;
  error: string | null;
  onSend: (content: string) => Promise<boolean>;
}) {
  const hintId = useId();
  const [value, setValue] = useState('');
  const [sending, setSending] = useState(false);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const tooLong = overLimit(value, most);
  const problem = tooLong ?? error;
  const ready = Boolean(value.trim()) && !tooLong && !sending;

  useAutosize(inputRef, value);

  async function submit() {
    if (!ready) return;
    const content = value.trim();
    setSending(true);
    setValue('');
    const sent = await onSend(content);
    setSending(false);
    if (!sent)
      setValue((typed) => (typed ? `${content}\n\n${typed}` : content));
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void submit();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (!isSendKey(event.nativeEvent)) return;
    event.preventDefault();
    void submit();
  }

  return (
    <form className={styles.composer} onSubmit={onSubmit}>
      {problem && (
        <p className={styles.problem} role="alert">
          {problem}
        </p>
      )}
      <div className={styles.composerSurface}>
        {about && (
          <p className={styles.about} title={about}>
            About: {about}
          </p>
        )}
        <textarea
          ref={inputRef}
          className={styles.input}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Tell it what happened"
          rows={1}
          aria-label="Message"
          aria-describedby={hintId}
        />
        <span id={hintId} className={styles.composerHint}>
          Shift + Enter for a new line
        </span>
        <button
          className={styles.send}
          type="submit"
          disabled={!ready}
          aria-busy={sending || undefined}
          aria-label="Send"
        >
          <ArrowUp size={16} />
        </button>
      </div>
    </form>
  );
}
