'use client';

import { useState } from 'react';

import type { Connection } from '@/entities/connection';
import { apiFetch } from '@/shared/api/browser';
import { RowMenu } from '@/shared/ui/action/RowMenu';
import { DateTime } from '@/shared/ui/data/DateTime';
import { Row } from '@/shared/ui/data/Row';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { RenameDialog } from './RenameDialog';

export function ConnectionRow({
  organizationId,
  connection,
}: {
  organizationId: string;
  connection: Connection;
}) {
  const [renaming, setRenaming] = useState(false);
  const { id, name, last_used_at } = connection;
  const path = `/organizations/${organizationId}/connections/${id}`;

  return (
    <>
      <Row
        name={name}
        detail={
          last_used_at ? (
            <>
              Last used <DateTime value={last_used_at} relative />
            </>
          ) : (
            'Not used yet'
          )
        }
      >
        <RowMenu
          label={`Options for ${name}`}
          items={[
            { label: 'Rename', onSelect: () => setRenaming(true) },
            {
              label: 'Remove',
              title: `Remove ${name}?`,
              description:
                'It stops sending updates at once. What it already sent stays.',
              confirmLabel: `Remove ${name}`,
              failure: 'Unable to remove this coding agent. Try again.',
              action: () => apiFetch(path, { method: 'DELETE' }),
            },
          ]}
        />
      </Row>
      <OverlayPresence>
        {renaming && (
          <RenameDialog
            path={path}
            name={name}
            onClose={() => setRenaming(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
