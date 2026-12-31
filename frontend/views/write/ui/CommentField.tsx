'use client';

import { ArrowUp, Check } from 'lucide-react';
import {
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react';

import { MOST_COMMENT_CHARACTERS } from '@/entities/comment';
import { isSendKey } from '@/shared/lib/send-key';
import { useAutosize } from '@/shared/lib/use-autosize';
import { MelosFace } from '@/shared/ui/brand/MelosFace';
import { useMelosOffer } from '../model/use-melos-offer';
import styles from './comments.module.css';

export function CommentField({
  label,
  first,
  quote,
  saves,
  asksMelos = false,
  pending,
  onType,
  onSend,
  onCancel,
}: {
  label: string;
  first: string;
  quote?: string;
  saves?: boolean;
  asksMelos?: boolean;
  pending: boolean;
  onType?: (text: string) => void;
  onSend: (text: string) => Promise<boolean>;
  onCancel?: () => void;
}) {
  const [text, setText] = useState(first);
  const field = useRef<HTMLTextAreaElement>(null);
  const takesFocus = useRef(saves);
  const offerId = useId();
  const {
    panel,
    offered,
    anchor,
    look,
    close,
    take,
    onKeyDown: chooseOffer,
  } = useMelosOffer(field, text, type);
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
    if (!saves) type('');
    if ((await onSend(content)) || saves) return;
    if (!field.current?.value) type(content);
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void send();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (chooseOffer(event)) return;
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
        placeholder={asksMelos ? `${label}, or ask @melos` : label}
        aria-controls={offered ? offerId : undefined}
        maxLength={MOST_COMMENT_CHARACTERS}
        value={text}
        readOnly={saves && pending}
        onChange={(event) => {
          type(event.target.value);
          if (asksMelos) look(event.target);
        }}
        onKeyDown={onKeyDown}
        onBlur={close}
      />
      {asksMelos && (
        <div
          ref={panel}
          id={offerId}
          className={styles.offer}
          popover="manual"
          role="status"
          onBeforeToggle={anchor}
        >
          <button
            type="button"
            tabIndex={-1}
            onPointerDown={(event) => event.preventDefault()}
            onClick={take}
          >
            <MelosFace />
            <strong>@melos</strong>
            <span>Ask it to change this post</span>
          </button>
        </div>
      )}
      <button
        className={styles.send}
        type="submit"
        disabled={pending || !text.trim()}
        aria-busy={pending || undefined}
        aria-label={saves ? 'Save' : 'Send'}
        data-hint={saves ? 'Save' : 'Send'}
      >
        {saves ? <Check aria-hidden="true" /> : <ArrowUp aria-hidden="true" />}
      </button>
    </form>
  );
}
