'use client';

import Link from 'next/link';
import {
  Fragment,
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
} from 'react';

import type { UpdateMap } from '@/entities/update';
import { parseTimestamp } from '@/shared/lib/calendar';
import { isPlainClick } from '@/shared/lib/plain-click';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DayLabel } from '@/shared/ui/data/DayLabel';
import { closenessLabel, placeAround } from '../model/map-layout';
import { useGlide } from '../model/use-glide';
import { MapCard } from './MapCard';
import styles from './map.module.css';

const STEPS: Record<string, number> = {
  ArrowRight: 1,
  ArrowDown: 1,
  ArrowLeft: -1,
  ArrowUp: -1,
};

export function UpdateMapView({
  personId,
  map: { update, close },
  hrefOf,
  onWalk,
}: {
  personId: string;
  map: UpdateMap;
  hrefOf: (updateId: string) => string;
  onWalk: (updateId: string) => void;
}) {
  const area = useRef<HTMLDivElement>(null);
  const stage = useGlide(update.id);
  const [pointed, setPointed] = useState<string | null>(null);
  const placed = placeAround(close);

  useEffect(() => {
    area.current?.scrollTo({ top: 0 });
  }, [update.id]);

  function step(event: KeyboardEvent<HTMLDivElement>) {
    const by = STEPS[event.key];
    if (!by || event.altKey || event.ctrlKey || event.metaKey) return;
    const links = [
      ...event.currentTarget.querySelectorAll<HTMLElement>('a[data-close]'),
    ];
    if (links.length === 0) return;
    event.preventDefault();
    const at = links.findIndex((link) => link === document.activeElement);
    const from = at < 0 && by < 0 ? 0 : at;
    links[(from + by + links.length) % links.length].focus();
  }

  return (
    <div ref={area} className={styles.area} onKeyDown={step}>
      <div ref={stage} className={styles.page}>
        <Fragment key={update.id}>
          {placed.length > 0 && (
            <svg
              className={styles.lines}
              viewBox="0 0 100 100"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              {placed.map(({ update: { id }, spot, width, opacity }) => (
                <line
                  key={id}
                  x1="50"
                  y1="50"
                  x2={spot.x}
                  y2={spot.y}
                  strokeWidth={width}
                  opacity={opacity}
                  data-pointed={pointed ? pointed === id : undefined}
                />
              ))}
            </svg>
          )}
          <MapCard update={update} own={update.person.id === personId} />
        </Fragment>
        {placed.length > 0 ? (
          <>
            <h3 className={styles.heading}>Close to this</h3>
            <ol className={styles.around}>
              {placed.map(({ update: other, score, spot }) => (
                <li
                  key={other.id}
                  className={styles.place}
                  data-side={spot.side}
                  data-update={other.id}
                  style={
                    {
                      '--x': `${spot.x}%`,
                      '--y': `${spot.y}%`,
                      '--closeness': `${score}%`,
                    } as CSSProperties
                  }
                >
                  <Link
                    className={styles.close}
                    data-close
                    href={hrefOf(other.id)}
                    prefetch={false}
                    onClick={(event) => {
                      if (!isPlainClick(event)) return;
                      event.preventDefault();
                      setPointed(null);
                      onWalk(other.id);
                    }}
                    onPointerEnter={() => setPointed(other.id)}
                    onPointerLeave={() => setPointed(null)}
                    onFocus={() => setPointed(other.id)}
                    onBlur={() => setPointed(null)}
                  >
                    <Avatar id={other.person.id} name={other.person.name} />
                    <span className={styles.closeText}>
                      <span className={styles.closeTitle}>
                        {other.headline}
                      </span>
                      <span className={styles.meta}>
                        {other.person.id === personId
                          ? 'You'
                          : other.person.name}
                        ,{' '}
                        <DayLabel
                          at={parseTimestamp(other.created_at).getTime()}
                        />
                        {other.posts.length > 0 && ', in a post'}
                        <span className={styles.spoken}>
                          , {closenessLabel(score)}
                        </span>
                      </span>
                    </span>
                    <span className={styles.bar} aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ol>
          </>
        ) : (
          <p className={styles.none}>Nothing close to this yet.</p>
        )}
      </div>
    </div>
  );
}
