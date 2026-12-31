'use client';

import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState, useTransition } from 'react';

import type { MemberPage } from '@/entities/member';
import {
  postsPath,
  type Post,
  type PostPage,
  type PostRow,
} from '@/entities/post';
import type { Team } from '@/entities/team';
import { useSignal } from '@/features/live-updates';
import {
  dayInWeekLabel,
  shiftDays,
  startOfWeek,
  weekLabel,
} from '@/shared/lib/date-range';
import { withSearchParams, type SearchChange } from '@/shared/lib/search-param';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { IconButton } from '@/shared/ui/action/IconButton';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import type { WeekFilters } from '../model/filters';
import { weekDays, weekKeys } from '../model/week-days';
import styles from './calendar.module.css';
import { CalendarDay } from './CalendarDay';
import type { DraggedPost } from './CalendarPost';
import { CalendarFilters } from './CalendarFilters';
import { WeekBar } from './WeekBar';

export function CalendarView({
  organizationId,
  personId,
  today,
  filters,
  first,
  members,
  teams,
}: {
  organizationId: string;
  personId: string;
  today: string;
  filters: WeekFilters;
  first: PostPage;
  members: MemberPage;
  teams: Team[];
}) {
  const router = useRouter();
  const params = useSearchParams();
  const [loading, startLoading] = useTransition();
  const [dragged, setDragged] = useState<DraggedPost | null>(null);
  const [said, setSaid] = useState('');
  const week = useRef<HTMLDivElement>(null);
  const focusNext = useRef<string | null>(null);
  const { items, revalidate, update } = useCursorPage<PostRow, PostPage>({
    first,
    select: ({ posts }) => posts,
    identify: ({ id }) => id,
    path: () => postsPath(organizationId, filters),
    fallbackError: 'Unable to load these posts. Try again.',
  });

  useSignal('post', revalidate);
  useSignal('comment', revalidate);

  const { from } = filters.days;
  const current = startOfWeek(today);
  const alone = members.members.length < 2;
  const ownShown =
    !filters.teamId && (!filters.personId || filters.personId === personId);

  useEffect(() => {
    week.current
      ?.querySelector('[data-today]')
      ?.scrollIntoView({ block: 'start' });
  }, [from]);

  useEffect(() => {
    if (!focusNext.current) return;
    week.current
      ?.querySelector<HTMLElement>(`[data-post="${focusNext.current}"]`)
      ?.focus();
    focusNext.current = null;
  }, [items]);

  const to = (change: SearchChange) =>
    withSearchParams(`/calendar?${params.toString()}`, change);

  function openWeek(start: string) {
    startLoading(() =>
      router.push(to({ week: start === current ? null : start }), {
        scroll: false,
      }),
    );
  }

  function pick(change: SearchChange) {
    startLoading(() => router.replace(to(change), { scroll: false }));
  }

  function showMoved(post: Post) {
    focusNext.current = post.id;
    update((rows) => rows.map((row) => (row.id === post.id ? post : row)));
    if (post.day) setSaid(`Moved to ${dayInWeekLabel(post.day, today)}`);
  }

  return (
    <>
      <SiteHeader
        title={weekLabel(from, today)}
        actions={
          <>
            <IconButton
              label="Earlier week"
              onClick={() => openWeek(shiftDays(from, -7))}
            >
              <ChevronLeft aria-hidden="true" />
            </IconButton>
            <IconButton
              label="Later week"
              onClick={() => openWeek(shiftDays(from, 7))}
            >
              <ChevronRight aria-hidden="true" />
            </IconButton>
            {!alone && (
              <CalendarFilters
                organizationId={organizationId}
                personId={personId}
                filters={filters}
                members={members}
                teams={teams}
                onChange={pick}
              />
            )}
          </>
        }
      />
      <PageBody flush layout="workspace">
        <div
          ref={week}
          className={styles.calendar}
          data-fill
          aria-busy={loading || undefined}
        >
          <WeekBar
            personId={personId}
            filters={filters}
            members={members}
            teams={teams}
            posts={items}
            isCurrent={from === current}
            onToday={() => openWeek(current)}
            onChange={pick}
          />
          <div className={styles.week}>
            {weekDays(items, { from, today, personId }).map(
              ({ day, posts }) => (
                <CalendarDay
                  key={day}
                  organizationId={organizationId}
                  personId={personId}
                  day={day}
                  today={today}
                  week={weekKeys(from)}
                  posts={posts}
                  named={!alone}
                  ownShown={ownShown}
                  dragged={dragged}
                  onDrag={setDragged}
                  onMoved={showMoved}
                />
              ),
            )}
          </div>
          <p className={styles.said} aria-live="polite">
            {said}
          </p>
        </div>
      </PageBody>
    </>
  );
}
