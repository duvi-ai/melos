'use client';

import {
  historyPath,
  type HistoryEntry,
  type HistoryPage,
  type PostSave,
} from '@/entities/post';
import { useSignal } from '@/features/live-updates';
import { byDay } from '@/shared/lib/by-day';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { MelosFace } from '@/shared/ui/brand/MelosFace';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import { DayDivider } from '@/shared/ui/data/DayDivider';
import { ListMore } from '@/shared/ui/data/ListMore';
import { HistoryWords } from './HistoryWords';
import styles from './side.module.css';

export type SeenSave = { save: PostSave; before: PostSave | null };

export function PostHistory({
  organizationId,
  postId,
  person,
  first,
  seenId,
  onSee,
}: {
  organizationId: string;
  postId: string;
  person: { id: string; name: string };
  first: HistoryPage;
  seenId: string | null;
  onSee: (seen: SeenSave | null) => void;
}) {
  const timeZone = useDisplayTimeZone();
  const { items, cursor, pending, error, loadMore, revalidate } = useCursorPage<
    HistoryEntry,
    HistoryPage
  >({
    first,
    select: ({ history }) => history,
    identify: ({ id }) => id,
    path: (next) => historyPath(organizationId, postId, next),
    fallbackError: 'Unable to load more history. Try again.',
  });
  const refresh = (id: string | null) => {
    if (id === postId) revalidate();
  };
  useSignal('post', refresh);
  useSignal('comment', refresh);

  const saves = items.filter((entry) => entry.kind === 'version');
  const saveOf = (number: number | null) =>
    saves.find(({ version_number }) => version_number === number);

  function content(entry: HistoryEntry) {
    const byMelos = entry.kind === 'version' && entry.made_by === 'melos';
    const by = (entry.kind !== 'version' && entry.person) || person;
    return (
      <>
        {byMelos ? (
          <MelosFace />
        ) : (
          <Avatar id={by.id} name={by.name} size="small" />
        )}
        <span className={styles.who}>
          <strong>
            {byMelos ? 'Melos' : by.id === person.id ? 'You' : by.name}
          </strong>
          <DateTime value={entry.created_at} clock />
        </span>
        <span className={styles.what}>
          <HistoryWords
            entry={entry}
            source={
              entry.kind === 'version' ? saveOf(entry.based_on) : undefined
            }
          />
        </span>
      </>
    );
  }

  return (
    <div className={styles.body}>
      {byDay(items, timeZone).map(({ day, at, items: entries }) => (
        <section key={day} className={styles.group}>
          <DayDivider at={at} />
          {entries.map((entry) =>
            entry.kind === 'version' ? (
              <button
                key={entry.id}
                type="button"
                className={styles.entry}
                aria-pressed={entry.id === seenId}
                onClick={() =>
                  onSee(
                    entry.id === seenId
                      ? null
                      : {
                          save: entry,
                          before: saveOf(entry.version_number - 1) ?? null,
                        },
                  )
                }
              >
                {content(entry)}
              </button>
            ) : (
              <div key={entry.id} className={styles.entry}>
                {content(entry)}
              </div>
            ),
          )}
        </section>
      ))}
      <ListMore
        more={cursor !== null}
        pending={pending}
        error={error}
        onMore={() => void loadMore()}
      />
    </div>
  );
}
