'use client';

import { X } from 'lucide-react';
import { useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';

import styles from './WordsInput.module.css';

function addWords(words: string[], typed: string): string[] {
  const all = [...words];
  for (const part of typed.split(',')) {
    const word = part.trim();
    const isNew = !all.some(
      (known) => known.toLowerCase() === word.toLowerCase(),
    );
    if (word && isNew) all.push(word);
  }
  return all;
}

export function WordsInput({
  id,
  words,
  placeholder,
  errorId,
  onChange,
}: {
  id: string;
  words: string[];
  placeholder: string;
  errorId?: string;
  onChange: (words: string[]) => void;
}) {
  const [typed, setTyped] = useState('');
  const input = useRef<HTMLInputElement>(null);

  function add() {
    onChange(addWords(words, typed));
    setTyped('');
  }

  function remove(word: string) {
    onChange(words.filter((other) => other !== word));
    input.current?.focus();
  }

  function press(event: KeyboardEvent<HTMLInputElement>) {
    if (event.nativeEvent.isComposing) return;
    if (event.key === 'Enter' || event.key === ',') {
      event.preventDefault();
      add();
    } else if (event.key === 'Backspace' && !typed && words.length > 0) {
      onChange(words.slice(0, -1));
    }
  }

  function keepFocus(event: PointerEvent<HTMLDivElement>) {
    if (event.target === input.current) return;
    event.preventDefault();
    input.current?.focus();
  }

  return (
    <div
      className={styles.box}
      data-invalid={errorId ? true : undefined}
      onPointerDown={keepFocus}
      onMouseDown={(event) => {
        if (event.target !== input.current) event.preventDefault();
      }}
    >
      {words.map((word) => (
        <span key={word} className={styles.word}>
          {word}
          <button
            type="button"
            className={styles.remove}
            aria-label={`Remove ${word}`}
            onClick={() => remove(word)}
          >
            <X aria-hidden="true" />
          </button>
        </span>
      ))}
      <input
        ref={input}
        id={id}
        className={styles.input}
        autoComplete="off"
        placeholder={placeholder}
        aria-invalid={errorId ? true : undefined}
        aria-describedby={errorId}
        value={typed}
        onChange={(event) => setTyped(event.target.value)}
        onKeyDown={press}
        onBlur={add}
      />
    </div>
  );
}
