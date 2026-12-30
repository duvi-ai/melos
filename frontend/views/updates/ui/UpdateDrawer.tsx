'use client';

import { updatePath, type Update } from '@/entities/update';
import { apiFetch } from '@/shared/api/browser';
import { ConfirmButton } from '@/shared/ui/action/ConfirmButton';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { Drawer } from '@/shared/ui/overlay/Drawer';
import styles from './updates.module.css';

export function UpdateDrawer({
  organizationId,
  personId,
  update,
  onClose,
  onDeleted,
}: {
  organizationId: string;
  personId: string;
  update: Update | null;
  onClose: () => void;
  onDeleted: () => void;
}) {
  if (!update)
    return (
      <Drawer open title="Update" onClose={onClose}>
        <EmptyState
          title="This update isn't here"
          description="The person who sent it may have deleted it."
        />
      </Drawer>
    );

  const own = update.person.id === personId;

  return (
    <Drawer
      open
      title={update.feature.name}
      onClose={onClose}
      footer={
        own && (
          <ConfirmButton
            variant="danger"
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
            Delete update
          </ConfirmButton>
        )
      }
    >
      <div className={styles.sender}>
        <Avatar id={update.person.id} name={update.person.name} />
        <div className={styles.main}>
          <p className={styles.person}>{own ? 'You' : update.person.name}</p>
          <p className={styles.meta}>
            <DateTime value={update.created_at} withTime />
          </p>
        </div>
      </div>
      <div className={styles.text}>
        <h3 className={styles.title}>{update.headline}</h3>
        {update.detail && <p className={styles.detail}>{update.detail}</p>}
      </div>
    </Drawer>
  );
}
