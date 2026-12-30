'use client';

import { useEffect, useRef, useState } from 'react';

import type { Update } from '@/entities/update';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import styles from './map.module.css';

export function MapCard({ update, own }: { update: Update; own: boolean }) {
  const title = useRef<HTMLHeadingElement>(null);
  const detail = useRef<HTMLParagraphElement>(null);
  const [whole, setWhole] = useState(false);
  const [cut, setCut] = useState(false);

  useEffect(() => {
    title.current?.focus({ preventScroll: true });
  }, []);

  useEffect(() => {
    const node = detail.current;
    if (!node || whole) return;
    const observer = new ResizeObserver(() =>
      setCut(node.scrollHeight > node.clientHeight + 1),
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [whole]);

  return (
    <article className={styles.card} data-update={update.id}>
      <div className={styles.sender}>
        <Avatar id={update.person.id} name={update.person.name} />
        <div>
          <p className={styles.person}>{own ? 'You' : update.person.name}</p>
          <p className={styles.meta}>
            <DateTime value={update.created_at} recent />
          </p>
        </div>
      </div>
      <h2 ref={title} className={styles.title} tabIndex={-1}>
        {update.headline}
      </h2>
      {update.detail && (
        <p
          ref={detail}
          className={styles.detail}
          data-whole={whole || undefined}
        >
          {update.detail}
        </p>
      )}
      {cut && (
        <button
          type="button"
          className={styles.more}
          aria-expanded={whole}
          onClick={() => setWhole(!whole)}
        >
          {whole ? 'Show less' : 'Read more'}
        </button>
      )}
    </article>
  );
}
