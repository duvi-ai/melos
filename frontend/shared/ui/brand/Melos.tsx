'use client';

import { useRef } from 'react';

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
        <path
          className={styles.body}
          d="M34.5 71C37.7 71 38.9 72.2 38.9 75.4C39 77.6 38.8 80.5 39.3 82.6C40.6 87.5 45 90.9 50.1 90.9C55.1 90.8 59.5 87.4 60.7 82.5C61.2 80.4 61 77.5 61.1 75.3C61.1 72.1 62.4 71 65.6 71C68.8 71 69.9 72.3 69.9 75.5C69.9 77.7 69.7 80.6 70.3 82.7C71.6 87.6 76 90.9 81 90.9C86.3 90.8 90.7 87.1 91.8 82C92.2 80 92 76.6 92 74.5C92 72 92 69.4 92 66.9C92 56.8 92 46.7 92 36.6C92 30 90.7 24 87 18.4C83.3 13 77.6 9.1 71 9.1C66.4 9.1 62.2 11 58.8 14C57.1 15.6 55.7 17.3 54.5 19.2C53.3 21.1 52.7 23.6 49.9 23.6C47.2 23.5 46.7 21.1 45.5 19.2C44.3 17.3 42.8 15.5 41.2 14C37.8 11 33.6 9.1 29 9.1C22.3 9.1 16.6 13.1 13 18.5C9.2 24.1 8 30.1 8 36.8C8 46.9 8 57 8 67C8 69.5 8 72 8 74.6C8 76.7 7.8 80.1 8.2 82.1C9.3 87.2 13.8 90.9 19.1 90.9C24.1 90.9 28.5 87.5 29.7 82.6C30.3 80.4 30.1 77.7 30.1 75.4C30.1 72.2 31.4 71 34.5 71Z"
        />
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
