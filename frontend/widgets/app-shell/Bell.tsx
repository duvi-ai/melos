'use client';

import { Bell as BellIcon } from 'lucide-react';
import { useId, useRef } from 'react';

import { anchorBelow, anchorBelowStart } from '@/shared/lib/anchor';
import { useAnchored } from '@/shared/lib/use-anchored';
import { IconButton } from '@/shared/ui/action/IconButton';
import { ListMore } from '@/shared/ui/data/ListMore';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { Count } from '@/shared/ui/status/Count';
import { useBell } from './bell-context';
import styles from './Bell.module.css';
import { BellEntryLink } from './BellEntryLink';

const MOST_COUNTED = 9;

export function Bell({ place }: { place: 'sidebar' | 'header' }) {
  const panelId = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const bell = useBell();
  const anchor = useAnchored(
    trigger,
    place === 'sidebar' ? anchorBelowStart : anchorBelow,
  );

  return (
    <div className={styles.bell} data-place={place}>
      <IconButton
        ref={trigger}
        className={styles.trigger}
        label={
          bell.newCount > 0
            ? `Notifications, ${bell.newCount} new`
            : 'Notifications'
        }
        popoverTarget={panelId}
      >
        <BellIcon aria-hidden="true" />
        <span className={styles.count} aria-hidden="true">
          <Count value={bell.newCount} most={MOST_COUNTED} highlight />
        </span>
      </IconButton>
      <div
        ref={panel}
        id={panelId}
        className={styles.panel}
        popover="auto"
        role="group"
        aria-label="Notifications"
        onBeforeToggle={anchor}
        onToggle={(event) => {
          if (event.newState !== 'open') {
            bell.close();
            return;
          }
          bell.open();
          event.currentTarget.scrollTop = 0;
          event.currentTarget
            .querySelector('a')
            ?.focus({ preventScroll: true });
        }}
      >
        <h2 className={styles.title}>Notifications</h2>
        {bell.entries.length > 0 ? (
          <ul className={styles.list}>
            {bell.entries.map((entry) => (
              <li key={entry.id}>
                <BellEntryLink
                  entry={entry}
                  isNew={bell.isNew(entry)}
                  onOpen={() => panel.current?.hidePopover()}
                />
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState
            title="You’re all caught up"
            description="Comments and replies for you show up here."
          />
        )}
        <ListMore
          more={bell.more}
          pending={bell.pending}
          error={bell.error}
          onMore={() => void bell.loadMore()}
          inset
        />
      </div>
    </div>
  );
}
