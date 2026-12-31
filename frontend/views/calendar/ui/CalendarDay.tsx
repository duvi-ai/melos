'use client';

import { useState, type DragEvent } from 'react';

import type { Post, PostRow } from '@/entities/post';
import { dayInWeekLabel } from '@/shared/lib/date-range';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import styles from './calendar.module.css';
import { CalendarPost, type DraggedPost } from './CalendarPost';
import { NewPostOnDay } from './NewPostOnDay';

const FEW = 8;

export function CalendarDay({
  organizationId,
  personId,
  day,
  today,
  week,
  posts,
  named,
  ownShown,
  dragged,
  onDrag,
  onMoved,
}: {
  organizationId: string;
  personId: string;
  day: string;
  today: string;
  week: string[];
  posts: PostRow[];
  named: boolean;
  ownShown: boolean;
  dragged: DraggedPost | null;
  onDrag: (dragged: DraggedPost | null) => void;
  onMoved: (post: Post) => void;
}) {
  const [all, setAll] = useState(false);
  const [over, setOver] = useState(false);
  const isPast = day < today;
  const takes = dragged !== null && !isPast && dragged.day !== day;
  const canAdd =
    ownShown && !isPast && posts.every(({ person }) => person.id !== personId);
  const label = dayInWeekLabel(day, today);

  function leave(event: DragEvent<HTMLElement>) {
    const to = event.relatedTarget;
    if (!(to instanceof Node && event.currentTarget.contains(to)))
      setOver(false);
  }

  return (
    <section
      className={styles.day}
      aria-label={label}
      data-today={day === today || undefined}
      data-over={(takes && over) || undefined}
      onDragOver={(event) => {
        if (!takes) return;
        event.preventDefault();
        setOver(true);
      }}
      onDragLeave={leave}
      onDrop={(event) => {
        if (!takes) return;
        event.preventDefault();
        setOver(false);
        onDrag(null);
        dragged.move(day);
      }}
    >
      <h2 className={styles.dayName}>{label}</h2>
      {posts.length > 0 && (
        <ul className={styles.posts}>
          {posts.slice(0, all ? undefined : FEW).map((post) => (
            <CalendarPost
              key={post.id}
              organizationId={organizationId}
              post={post}
              isOwn={post.person.id === personId}
              named={named}
              today={today}
              week={week}
              onDrag={onDrag}
              onMoved={onMoved}
            />
          ))}
        </ul>
      )}
      {posts.length > FEW && (
        <PanelButton
          variant="quiet"
          size="small"
          onClick={() => setAll((shown) => !shown)}
        >
          {all ? 'Show fewer' : `${posts.length - FEW} more`}
        </PanelButton>
      )}
      {canAdd && <NewPostOnDay organizationId={organizationId} day={day} />}
      {!canAdd && posts.length === 0 && (
        <p className={styles.none}>Nothing planned</p>
      )}
    </section>
  );
}
