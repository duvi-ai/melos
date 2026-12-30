'use client';

import { useRef } from 'react';

import { MELOS_BODY } from './melos-shape';
import styles from './Melos.module.css';
import { MelosProp, type MelosAct } from './MelosProp';
import { useLively } from './use-lively';

export function Melos({
  act,
  text,
  onLeft,
}: {
  act: MelosAct;
  text?: string;
  onLeft?: () => void;
}) {
  const actor = useRef<HTMLDivElement>(null);
  const face = useRef<SVGGElement>(null);
  useLively(actor, face);

  return (
    <div
      ref={actor}
      className={styles.actor}
      data-act={act}
      aria-hidden="true"
      onAnimationEnd={(event) => {
        if (act === 'leave' && event.target === event.currentTarget) onLeft?.();
      }}
    >
      <svg className={styles.logo} viewBox="6 6 88 88">
        <path className={styles.body} d={MELOS_BODY} />
        <g ref={face} className={styles.face}>
          <g className={styles.calm}>
            <ellipse cx="34.5" cy="42.3" rx="5.1" ry="7.7" />
            <ellipse cx="65.5" cy="42.3" rx="5.1" ry="7.7" />
            <path d="M42 50.4A8.8 8.8 0 0 0 58 50.4" />
          </g>
          <g className={styles.glad}>
            <path d="M28.5 44.5A6 6.5 0 0 1 40.5 44.5" />
            <path d="M59.5 44.5A6 6.5 0 0 1 71.5 44.5" />
            <path
              className={styles.laugh}
              d="M39 50.5H61A11 11 0 0 1 39 50.5Z"
            />
          </g>
          <ellipse className={styles.gasp} cx="50" cy="56" rx="7" ry="8.5" />
        </g>
      </svg>
      <MelosProp act={act} text={text} />
    </div>
  );
}
