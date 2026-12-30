'use client';

import { useEffect, useEffectEvent, useRef } from 'react';

import { isPressIn, readSelectedQuote, type Quote } from '../model/quote';
import type { Mark } from '../model/use-comments';
import styles from './write.module.css';

const SETTLE_MS = 200;

export function PostWords({
  text,
  mark,
  onPick,
}: {
  text: string;
  mark: Mark | null;
  onPick: (quote: Quote | null) => void;
}) {
  const words = useRef<HTMLParagraphElement>(null);
  const pick = useEffectEvent(onPick);

  useEffect(() => {
    let timer: number | undefined;
    function onSelect() {
      const within = words.current;
      if (!within) return;
      const quote = readSelectedQuote(within);
      if (!quote && !isPressIn(within)) return;
      window.clearTimeout(timer);
      timer = window.setTimeout(() => pick(quote), SETTLE_MS);
    }
    document.addEventListener('selectionchange', onSelect);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('selectionchange', onSelect);
    };
  }, []);

  if (!text)
    return (
      <p className={styles.text}>
        <span className={styles.quiet}>Nothing written yet.</span>
      </p>
    );

  return (
    <p ref={words} className={styles.text}>
      {mark ? (
        <>
          {text.slice(0, mark.start)}
          <mark>{text.slice(mark.start, mark.end)}</mark>
          {text.slice(mark.end)}
        </>
      ) : (
        text
      )}
    </p>
  );
}
