'use client';

import Link from 'next/link';
import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type MouseEvent,
} from 'react';

import type { Update, UpdateMap } from '@/entities/update';
import { parseTimestamp } from '@/shared/lib/calendar';
import { isPlainClick } from '@/shared/lib/plain-click';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DayLabel } from '@/shared/ui/data/DayLabel';
import { closenessLabel, joinedTo, pointsOf } from '../model/map-layout';
import { useWalk } from '../model/use-walk';
import { MapCard } from './MapCard';
import styles from './map.module.css';

const STEPS: Record<string, number> = {
  ArrowRight: 1,
  ArrowDown: 1,
  ArrowLeft: -1,
  ArrowUp: -1,
};

const CIRCLE_EDGE = 0.42;

export function UpdateMapView({
  personId,
  map,
  hrefOf,
  onPoint,
  onWalk,
}: {
  personId: string;
  map: UpdateMap;
  hrefOf: (updateId: string) => string;
  onPoint: (updateId: string) => void;
  onWalk: (updateId: string) => void;
}) {
  const area = useRef<HTMLDivElement>(null);
  const { stage, placed } = useWalk(map);
  const [pointed, setPointed] = useState<string | null>(null);
  const { update } = map;

  useEffect(() => {
    area.current?.scrollTo({ top: 0 });
  }, [update.id]);

  const points = pointsOf(update.id, placed);
  const joined = pointed ? joinedTo(pointed, placed) : null;

  function lineBetween(from: string, to: string) {
    const start = points.get(from);
    const end = points.get(to);
    return {
      'data-from': from,
      'data-to': to,
      x1: start?.x,
      y1: start?.y,
      x2: end?.x,
      y2: end?.y,
    };
  }

  const nameOf = ({ person }: Update) =>
    person.id === personId ? 'You' : person.name;

  function point(updateId: string) {
    setPointed(updateId);
    onPoint(updateId);
  }

  function walkTo(event: MouseEvent, updateId: string) {
    if (!isPlainClick(event)) return;
    event.preventDefault();
    setPointed(null);
    onWalk(updateId);
  }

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
        <svg
          className={styles.lines}
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          {placed.flatMap(({ update: { id }, linked }) =>
            linked.map((other) => (
              <line
                key={`${id} ${other}`}
                className={styles.linked}
                {...lineBetween(id, other)}
                data-pointed={
                  pointed ? pointed === id || pointed === other : undefined
                }
              />
            )),
          )}
          {placed.map(({ update: { id }, width, opacity }) => (
            <line
              key={id}
              {...lineBetween(update.id, id)}
              strokeWidth={width}
              opacity={opacity}
              data-pointed={pointed ? pointed === id : undefined}
            />
          ))}
        </svg>
        <MapCard key={update.id} update={update} person={nameOf(update)} />
        {placed.length > 0 ? (
          <>
            <h3 className={styles.heading}>Close to this</h3>
            <ol className={styles.around}>
              {placed.map(({ update: other, score, spot, dots }) => (
                <li
                  key={other.id}
                  className={styles.place}
                  data-side={spot.side}
                  data-update={other.id}
                  data-joined={joined?.has(other.id)}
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
                    onClick={(event) => walkTo(event, other.id)}
                    onPointerEnter={() => point(other.id)}
                    onPointerLeave={() => setPointed(null)}
                    onFocus={() => point(other.id)}
                    onBlur={() => setPointed(null)}
                  >
                    <Avatar id={other.person.id} name={other.person.name} />
                    <span className={styles.closeText}>
                      <span className={styles.closeTitle}>
                        {other.headline}
                      </span>
                      <span className={styles.meta}>
                        {nameOf(other)},{' '}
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
                  <div className={styles.further} aria-hidden="true">
                    <svg className={styles.stems}>
                      {dots.map(({ update: { id }, offset }) => (
                        <line
                          key={id}
                          x1={`${offset.x * CIRCLE_EDGE}rem`}
                          y1={`${offset.y * CIRCLE_EDGE}rem`}
                          x2={`${offset.x}rem`}
                          y2={`${offset.y}rem`}
                        />
                      ))}
                    </svg>
                    {dots.map(({ update: further, offset }) => (
                      <Link
                        key={further.id}
                        className={styles.dot}
                        style={{
                          left: `${offset.x}rem`,
                          top: `${offset.y}rem`,
                        }}
                        href={hrefOf(further.id)}
                        prefetch={false}
                        tabIndex={-1}
                        data-hint={`${nameOf(further)}: ${further.headline}`}
                        onClick={(event) => walkTo(event, further.id)}
                        onPointerEnter={() => onPoint(further.id)}
                      >
                        <Avatar
                          id={further.person.id}
                          name={further.person.name}
                          size="dot"
                        />
                      </Link>
                    ))}
                  </div>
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
