import { Trash2, Waypoints } from 'lucide-react';
import Link from 'next/link';

import { updatePath, type Update } from '@/entities/update';
import { apiFetch } from '@/shared/api/browser';
import { isPlainClick } from '@/shared/lib/plain-click';
import { ConfirmButton } from '@/shared/ui/action/ConfirmButton';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import type { ReadMap } from '../model/use-update-maps';
import { PostLink } from './PostLink';
import styles from './updates.module.css';

export function UpdateRow({
  organizationId,
  personId,
  update,
  today,
  dated,
  open,
  read,
  mapHref,
  onToggle,
  onOpenMap,
  onDeleted,
}: {
  organizationId: string;
  personId: string;
  update: Update;
  today: string;
  dated: boolean;
  open: boolean;
  read: ReadMap | undefined;
  mapHref: string;
  onToggle: () => void;
  onOpenMap: () => void;
  onDeleted: () => void;
}) {
  const own = update.person.id === personId;
  const map = typeof read === 'object' ? read : null;
  const close = map?.close.length ?? 0;
  const shown = map?.update ?? update;

  return (
    <li className={styles.item} data-open={open || undefined}>
      <button
        type="button"
        className={styles.row}
        data-row={update.id}
        aria-expanded={open}
        onClick={onToggle}
      >
        <Avatar id={update.person.id} name={update.person.name} />
        <span className={styles.main}>
          <span className={styles.meta}>
            <span className={styles.person}>
              {own ? 'You' : update.person.name}
            </span>
            <span>{update.feature.name}</span>
            <span className={styles.when}>
              {shown.posts.length > 0 && !open && 'In a post, '}
              <DateTime
                value={update.created_at}
                recent={dated}
                clock={!dated}
              />
            </span>
          </span>
          <span className={styles.headline}>{update.headline}</span>
        </span>
      </button>
      {open && (
        <div className={styles.opened}>
          {update.detail && <p className={styles.detail}>{update.detail}</p>}
          <div className={styles.actions}>
            {read && (
              <>
                {close > 0 && (
                  <Link
                    className={styles.toMap}
                    href={mapHref}
                    prefetch={false}
                    onClick={(event) => {
                      if (!isPlainClick(event)) return;
                      event.preventDefault();
                      onOpenMap();
                    }}
                  >
                    <Waypoints aria-hidden="true" />
                    {close === 1 ? '1 close update' : `${close} close updates`}
                  </Link>
                )}
                <PostLink
                  organizationId={organizationId}
                  update={shown}
                  today={today}
                  place="feed"
                />
                {own && (
                  <span className={styles.remove}>
                    <ConfirmButton
                      label="Delete update"
                      title="Delete this update?"
                      description="No post can use it after this. Posts already written stay."
                      confirmLabel="Delete update"
                      failure="Unable to delete this update. Try again."
                      action={() =>
                        apiFetch(updatePath(organizationId, update.id), {
                          method: 'DELETE',
                        })
                      }
                      onDone={onDeleted}
                    >
                      <Trash2 aria-hidden="true" />
                    </ConfirmButton>
                  </span>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </li>
  );
}
