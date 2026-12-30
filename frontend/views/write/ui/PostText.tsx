'use client';

import {
  useEffect,
  useImperativeHandle,
  useRef,
  type KeyboardEvent,
  type Ref,
} from 'react';
import { flushSync } from 'react-dom';

import { useAutosize } from '@/shared/lib/use-autosize';
import { endOfChange } from '../model/steps';
import styles from './write.module.css';

export type PostTextHandle = {
  show: (text: string) => void;
};

export function PostText({
  ref,
  value,
  takesFocus,
  onChange,
  onUndo,
  onRedo,
}: {
  ref: Ref<PostTextHandle>;
  value: string;
  takesFocus: boolean;
  onChange: (text: string, composing: boolean) => void;
  onUndo: () => void;
  onRedo: () => void;
}) {
  const field = useRef<HTMLTextAreaElement>(null);
  const focusFirst = useRef(takesFocus);
  useAutosize(field, value);

  useEffect(() => {
    const input = field.current;
    if (!input || !focusFirst.current) return;
    focusFirst.current = false;
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }, []);

  useImperativeHandle(
    ref,
    () => ({
      show(text) {
        const input = field.current;
        if (!input) return;
        const caret = endOfChange(input.value, text);
        flushSync(() => onChange(text, false));
        input.focus();
        input.setSelectionRange(caret, caret);
      },
    }),
    [onChange],
  );

  function onKeyDown(event: KeyboardEvent) {
    if (!event.metaKey && !event.ctrlKey) return;
    const key = event.key.toLowerCase();
    if (key !== 'z' && !(key === 'y' && event.ctrlKey)) return;
    event.preventDefault();
    if (key === 'y' || event.shiftKey) onRedo();
    else onUndo();
  }

  return (
    <textarea
      ref={field}
      className={styles.text}
      aria-label="Post text"
      placeholder="Start writing"
      value={value}
      onChange={({ target, nativeEvent }) =>
        onChange(
          target.value,
          nativeEvent instanceof InputEvent && nativeEvent.isComposing,
        )
      }
      onCompositionEnd={(event) => onChange(event.currentTarget.value, false)}
      onKeyDown={onKeyDown}
    />
  );
}
