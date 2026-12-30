'use client';

import { useSearchParams } from 'next/navigation';
import { useEffect, useRef, type ReactNode } from 'react';

import {
  isFiltered,
  type Update,
  type UpdateFilters,
  type UpdatePage,
} from '@/entities/update';
import { byDay } from '@/shared/lib/by-day';
import { withSearchParams } from '@/shared/lib/search-param';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { DayLabel } from '@/shared/ui/data/DayLabel';
import { ListMore } from '@/shared/ui/data/ListMore';
import { useUpdateFeed } from '../model/use-update-feed';
import type { ReadMap } from '../model/use-update-maps';
import { UpdateRow } from './UpdateRow';
import { UpdatesEmpty } from './UpdatesEmpty';
import styles from './updates.module.css';

export function UpdateFeed({
  organizationId,
  personId,
  mcpUrl,
  today,
  filters,
  first,
  maps,
  readingId,
  covered,
  tags,
  onRead,
  onOpenMap,
}: {
  organizationId: string;
  personId: string;
  mcpUrl: string;
  today: string;
  filters: UpdateFilters;
  first: UpdatePage;
  maps: ReadonlyMap<string, ReadMap>;
  readingId: string | null;
  covered: boolean;
  tags: ReactNode;
  onRead: (updateId: string | null) => void;
  onOpenMap: (updateId: string) => void;
}) {
  const {
    top,
    items,
    cursor,
    pending,
    error,
    waiting,
    loadMore,
    showNewest,
    remove,
  } = useUpdateFeed(organizationId, filters, first);
  const timeZone = useDisplayTimeZone();
  const params = useSearchParams();
  const feed = useRef<HTMLDivElement>(null);
  const wasCovered = useRef(covered);
  const here = `/updates?${params.toString()}`;

  useEffect(() => {
    if (wasCovered.current && !covered)
      (
        feed.current?.querySelector<HTMLElement>('[aria-expanded="true"]') ??
        top.current
      )?.focus({ preventScroll: true });
    wasCovered.current = covered;
  }, [covered, top]);

  function forget(updateId: string) {
    remove(updateId);
    onRead(null);
  }

  const rows = (updates: Update[]) => (
    <ul className={styles.rows}>
      {updates.map((update) => (
        <UpdateRow
          key={update.id}
          organizationId={organizationId}
          personId={personId}
          update={update}
          today={today}
          dated={filters.query !== null}
          open={update.id === readingId}
          read={maps.get(update.id)}
          mapHref={withSearchParams(here, { open: update.id })}
          onToggle={() => onRead(update.id === readingId ? null : update.id)}
          onOpenMap={() => onOpenMap(update.id)}
          onDeleted={() => forget(update.id)}
        />
      ))}
    </ul>
  );

  return (
    <div ref={feed} className={styles.feed} data-covered={covered || undefined}>
      <div className={styles.column}>
        <div ref={top} className={styles.top} tabIndex={-1} />
        <div className={styles.waiting} aria-live="polite">
          {waiting > 0 && (
            <PanelButton variant="primary" size="small" onClick={showNewest}>
              {waiting === 1 ? '1 new update' : `${waiting} new updates`}
            </PanelButton>
          )}
        </div>
        {tags}
        {items.length === 0 && (
          <UpdatesEmpty
            organizationId={organizationId}
            mcpUrl={mcpUrl}
            filtered={isFiltered(filters)}
          />
        )}
        {filters.query && items.length > 0
          ? rows(items)
          : byDay(items, timeZone).map(({ day, at, items: updates }) => (
              <section key={day}>
                <h2 className={styles.day}>
                  <DayLabel at={at} />
                </h2>
                {rows(updates)}
              </section>
            ))}
        <ListMore
          more={cursor !== null}
          pending={pending}
          error={error}
          onMore={() => void loadMore()}
        />
      </div>
    </div>
  );
}
