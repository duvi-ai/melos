'use client';

import { useState } from 'react';

import type { ErrorMessages } from '@/shared/lib/use-request';
import { useWrite } from '@/shared/lib/use-write';
import { ConfirmDialog } from '../overlay/ConfirmDialog';
import { ActionMenu } from './ActionMenu';

export type RowMenuItem = {
  label: string;
  title: string;
  description: string;
  confirmLabel: string;
  failure: string;
  errors?: ErrorMessages;
  action: () => Promise<unknown>;
};

export function RowMenu({ label, item }: { label: string; item: RowMenuItem }) {
  const [open, setOpen] = useState(false);
  const { pending, error, run, touch } = useWrite();

  async function confirm() {
    const result = await run(item.action, item.failure, item.errors);
    if (result.ok) setOpen(false);
  }

  return (
    <>
      <ActionMenu
        label={label}
        items={[
          {
            label: item.label,
            onSelect: () => {
              touch();
              setOpen(true);
            },
          },
        ]}
      />
      <ConfirmDialog
        open={open}
        title={item.title}
        description={item.description}
        confirmLabel={item.confirmLabel}
        pending={pending}
        error={error}
        onConfirm={() => void confirm()}
        onCancel={() => setOpen(false)}
      />
    </>
  );
}
