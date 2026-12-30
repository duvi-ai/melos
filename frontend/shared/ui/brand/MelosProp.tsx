import type { CSSProperties } from 'react';

import styles from './Melos.module.css';

export type MelosAct =
  'mail' | 'leave' | 'sent' | 'key' | 'sign' | 'badge' | 'cheer';

const COLORS = [
  'var(--color-person-1)',
  'var(--color-person-3)',
  'var(--color-person-4)',
  'var(--color-person-5)',
  'var(--color-person-7)',
  'var(--color-person-10)',
];

const NOTES = Array.from({ length: 16 }, (_, index) => {
  const angle = (index / 16) * 2 * Math.PI;
  const reach = 90 + ((index * 37) % 110);
  return {
    glyph: index % 2 ? '♫' : '♪',
    style: {
      '--x': `${Math.round(Math.cos(angle) * reach)}px`,
      '--y': `${Math.round(Math.sin(angle) * reach * 0.8) - 60}px`,
      '--turn': `${index * 30 - 200}deg`,
      '--color': COLORS[index % COLORS.length],
    } as CSSProperties,
  };
});

export function MelosProp({ act, text }: { act: MelosAct; text?: string }) {
  if (act === 'mail' || act === 'leave')
    return (
      <svg className={styles.mail} viewBox="0 0 58 42">
        <path d="M2 2H56V40H2Z" />
        <path d="M2 3L29 25L56 3" />
      </svg>
    );
  if (act === 'key')
    return (
      <svg className={styles.key} viewBox="0 0 60 30">
        <path d="M23 15A9 9 0 1 0 5 15A9 9 0 1 0 23 15H54V24M44 15V22" />
      </svg>
    );
  if (act === 'badge')
    return <span className={styles.badge}>{text || 'Hello'}</span>;
  if (act === 'sign') return <Sign text={text} />;
  if (act === 'cheer')
    return (
      <>
        <Sign text={text} />
        {NOTES.map(({ glyph, style }, index) => (
          <span key={index} className={styles.note} style={style}>
            {glyph}
          </span>
        ))}
      </>
    );
  return null;
}

function Sign({ text }: { text?: string }) {
  return (
    <>
      <span className={styles.pole} />
      <span className={styles.sign}>{text || 'Your sign here'}</span>
    </>
  );
}
