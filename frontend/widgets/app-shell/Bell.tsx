'use client';

import { Bell as BellIcon } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';

import { anchorBelow, anchorBelowStart } from '@/shared/lib/anchor';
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
  const [open, setOpen] = useState(false);
  const bell = useBell();
  const anchor = place === 'sidebar' ? anchorBelowStart : anchorBelow;

  useEffect(() => {
    if (!open) return;
    function follow() {
      if (panel.current) anchor(panel.current, trigger.current);
    }
    window.addEventListener('resize', follow);
    return () => window.removeEventListener('resize', follow);
  }, [open, anchor]);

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
        onBeforeToggle={(event) => {
          if (event.newState === 'open')
            anchor(event.currentTarget, trigger.current);
        }}
        onToggle={(event) => {
          const opened = event.newState === 'open';
          setOpen(opened);
          if (!opened) {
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
