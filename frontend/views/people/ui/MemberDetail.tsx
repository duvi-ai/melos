'use client';

import { useId, useRef } from 'react';

import type { Member } from '@/entities/member';
import { anchorBelowStart } from '@/shared/lib/anchor';
import styles from './member-detail.module.css';

const NAMES_WIDE = 2;
const NAMES_NARROW = 1;

function More({ count, on }: { count: number; on: 'wide' | 'narrow' }) {
  if (count <= 0) return null;
  return (
    <span className={styles.more} data-on={on}>
      +{count}
    </span>
  );
}

export function MemberDetail({
  member,
  team,
}: {
  member: Member;
  team?: string;
}) {
  const cardId = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const about = [member.job_title || member.email, team]
    .filter(Boolean)
    .join(' · ');
  const { agents } = member;
  const [first, second] = agents;
  const all = `${about} · ${agents.join(', ') || 'No agent yet'}`;

  return (
    <>
      <button
        ref={trigger}
        type="button"
        className={styles.detail}
        popoverTarget={cardId}
        title={all}
        aria-label={`About ${member.name}: ${all}`}
      >
        <span className={styles.about}>{about}</span>
        <span className={styles.agents}>
          <span className={styles.names}>
            {first ?? 'No agent yet'}
            {second && <span className={styles.second}>, {second}</span>}
          </span>
          <More count={agents.length - NAMES_WIDE} on="wide" />
          <More count={agents.length - NAMES_NARROW} on="narrow" />
        </span>
      </button>
      <div
        id={cardId}
        className={styles.card}
        role="group"
        aria-label={`About ${member.name}`}
        popover="auto"
        onBeforeToggle={(event) => {
          if (event.newState === 'open')
            anchorBelowStart(event.currentTarget, trigger.current);
        }}
      >
        <p className={styles.name}>{member.name}</p>
        <p>{about}</p>
        {agents.length > 0 ? (
          <ul className={styles.list}>
            {agents.map((name) => (
              <li key={name}>{name}</li>
            ))}
          </ul>
        ) : (
          <p className={styles.list}>No agent yet</p>
        )}
      </div>
    </>
  );
}
