'use client';

import { useSearchParams } from 'next/navigation';
import { useState } from 'react';

import {
  isFiltered,
  type Update,
  type UpdateFilters,
  type UpdatePage,
} from '@/entities/update';
import { byDay } from '@/shared/lib/by-day';
import {
  pushSearchParams,
  replaceSearchParams,
  withSearchParams,
} from '@/shared/lib/search-param';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { DayDivider } from '@/shared/ui/data/DayDivider';
import { ListMore } from '@/shared/ui/data/ListMore';
import { SettingsCard } from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { useUpdateFeed } from '../model/use-update-feed';
import { UpdateDrawer } from './UpdateDrawer';
import { UpdateRow } from './UpdateRow';
import { UpdatesEmpty } from './UpdatesEmpty';
import styles from './updates.module.css';

export function UpdateFeed({
  organizationId,
  personId,
  mcpUrl,
  filters,
  first,
  opened,
}: {
  organizationId: string;
  personId: string;
  mcpUrl: string;
  filters: UpdateFilters;
  first: UpdatePage;
  opened: Update | null;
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
  const [visited, setVisited] = useState<Update[]>([]);
  const openId = params.get('open');
  const here = `/updates?${params.toString()}`;

  function open(update: Update) {
    setVisited((before) => [...before, update]);
    pushSearchParams({ open: update.id });
  }

  const row = (update: Update) => (
    <UpdateRow
      key={update.id}
      update={update}
      own={update.person.id === personId}
      dated={filters.query !== null}
      href={withSearchParams(here, { open: update.id })}
      onOpen={() => open(update)}
    />
  );

  function forget(updateId: string) {
    remove(updateId);
    setVisited((before) => before.filter(({ id }) => id !== updateId));
    replaceSearchParams({ open: null });
  }

  return (
    <div className={styles.feed}>
      <div ref={top} className={styles.top} tabIndex={-1} />
      <div className={styles.waiting} aria-live="polite">
        {waiting > 0 && (
          <PanelButton variant="primary" size="small" onClick={showNewest}>
            {waiting === 1 ? '1 new update' : `${waiting} new updates`}
          </PanelButton>
        )}
      </div>
      {items.length === 0 && (
        <UpdatesEmpty
          organizationId={organizationId}
          mcpUrl={mcpUrl}
          filtered={isFiltered(filters)}
        />
      )}
      {filters.query && items.length > 0 ? (
        <SettingsCard>{items.map(row)}</SettingsCard>
      ) : (
        byDay(items, timeZone).map(({ day, at, items: updates }) => (
          <section key={day} className={styles.day}>
            <DayDivider at={at} />
            <SettingsCard>{updates.map(row)}</SettingsCard>
          </section>
        ))
      )}
      <ListMore
        more={cursor !== null}
        pending={pending}
        error={error}
        onMore={() => void loadMore()}
      />
      <OverlayPresence>
        {openId && (
          <UpdateDrawer
            organizationId={organizationId}
            personId={personId}
            update={
              [...items, ...visited, opened].find(
                (update) => update?.id === openId,
              ) ?? null
            }
            onClose={() => pushSearchParams({ open: null })}
            onDeleted={() => forget(openId)}
          />
        )}
      </OverlayPresence>
    </div>
  );
}
