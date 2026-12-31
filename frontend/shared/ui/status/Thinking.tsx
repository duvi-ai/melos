'use client';

import { ChevronRight } from 'lucide-react';
import { useState } from 'react';

import { Markdown } from '../data/Markdown';
import styles from './Thinking.module.css';

export type ThinkingPart = { kind: 'thought' | 'step'; text: string };

export function Thinking({
  parts,
  active,
  seconds,
}: {
  parts: ThinkingPart[];
  active: boolean;
  seconds: number;
}) {
  const [chosen, setChosen] = useState<boolean | null>(null);
  const open = chosen ?? active;

  return (
    <div className={styles.thinking} data-active={active}>
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        onClick={() => setChosen(!open)}
      >
        <ChevronRight aria-hidden="true" className={styles.caret} />
        <span className={styles.label}>
          {active ? 'Thinking' : `Thought for ${Math.max(1, seconds)} s`}
        </span>
      </button>
      {open && (
        <div className={styles.body}>
          {parts.map(({ kind, text }, index) =>
            kind === 'step' ? (
              <p key={index} className={styles.step}>
                {text}
              </p>
            ) : (
              <Markdown key={index}>{text}</Markdown>
            ),
          )}
        </div>
      )}
    </div>
  );
}
