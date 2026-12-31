'use client';

import Link from 'next/link';
import { useRef } from 'react';

import {
  movePost,
  postHref,
  PostStatus,
  topicOf,
  type Post,
  type PostRow,
} from '@/entities/post';
import { dayInWeekLabel } from '@/shared/lib/date-range';
import { useRequest } from '@/shared/lib/use-request';
import { ActionMenu } from '@/shared/ui/action/ActionMenu';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DayPicker } from '@/shared/ui/field/DayPicker';
import styles from './calendar.module.css';

const DRAG_TYPE = 'application/x-melos-post';

export type DraggedPost = {
  day: string | null;
  move: (day: string) => void;
};

export function CalendarPost({
  organizationId,
  post,
  isOwn,
  named,
  today,
  week,
  onDrag,
  onMoved,
}: {
  organizationId: string;
  post: PostRow;
  isOwn: boolean;
  named: boolean;
  today: string;
  week: string[];
  onDrag: (dragged: DraggedPost | null) => void;
  onMoved: (post: Post) => void;
}) {
  const picker = useRef<HTMLInputElement>(null);
  const { pending, error, run } = useRequest();
  const movable = isOwn && post.state !== 'posted';
  const { comment_count: comments } = post;

  async function move(day: string) {
    const result = await run(
      () => movePost(organizationId, post.id, day),
      'Unable to move this post. Try again.',
    );
    if (result.ok) onMoved(result.value);
  }

  return (
    <li
      className={styles.post}
      aria-busy={pending || undefined}
      draggable={movable && !pending}
      onDragStart={(event) => {
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData(DRAG_TYPE, post.id);
        onDrag({ day: post.day, move: (day) => void move(day) });
      }}
      onDragEnd={() => onDrag(null)}
    >
      <Link
        className={styles.open}
        href={postHref(post.id, isOwn)}
        prefetch={false}
        draggable={false}
        data-post={post.id}
      >
        {named && (
          <span className={styles.person}>
            <Avatar id={post.person.id} name={post.person.name} size="small" />
            <span>{isOwn ? 'You' : post.person.name}</span>
          </span>
        )}
        <span className={styles.topic}>{topicOf(post)}</span>
        <PostStatus post={post} />
        {comments > 0 && (
          <span className={styles.comments}>
            {comments === 1 ? '1 comment' : `${comments} comments`}
          </span>
        )}
      </Link>
      {movable && (
        <div className={styles.tools}>
          <ActionMenu
            label={`More for ${topicOf(post)}`}
            disabled={pending}
            items={[
              ...week
                .filter((day) => day >= today && day !== post.day)
                .map((day) => ({
                  label: `Move to ${day === today ? 'today' : dayInWeekLabel(day, today)}`,
                  onSelect: () => void move(day),
                })),
              {
                label: 'Move to another day',
                onSelect: () => picker.current?.showPicker(),
              },
            ]}
          />
          <DayPicker
            ref={picker}
            value={post.day}
            min={today}
            onPick={(day) => void move(day)}
          />
        </div>
      )}
      {error && (
        <p className={styles.failed} role="alert">
          {error}
        </p>
      )}
    </li>
  );
}
