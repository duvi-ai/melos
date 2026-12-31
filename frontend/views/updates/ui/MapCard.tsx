'use client';

import { useEffect, useRef } from 'react';

import type { Update } from '@/entities/update';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import styles from './map.module.css';

export function MapCard({
  update,
  person,
}: {
  update: Update;
  person: string;
}) {
  const title = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    title.current?.focus({ preventScroll: true });
  }, []);

  return (
    <article className={styles.card} data-update={update.id}>
      <div className={styles.sender}>
        <Avatar id={update.person.id} name={update.person.name} />
        <div>
          <p className={styles.person}>{person}</p>
          <p className={styles.meta}>
            <DateTime value={update.created_at} recent />
          </p>
        </div>
      </div>
      <h2 ref={title} className={styles.title} tabIndex={-1}>
        {update.headline}
      </h2>
      {update.detail && <p className={styles.detail}>{update.detail}</p>}
    </article>
  );
}
