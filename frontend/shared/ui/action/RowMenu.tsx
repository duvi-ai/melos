'use client';

import { useState } from 'react';

import type { ErrorMessages } from '@/shared/lib/use-request';
import { useWrite } from '@/shared/lib/use-write';
import { ConfirmDialog } from '../overlay/ConfirmDialog';
import { ActionMenu } from './ActionMenu';

type PlainItem = { label: string; danger?: boolean; onSelect: () => void };

type ConfirmItem = {
  label: string;
  title: string;
  description: string;
  confirmLabel: string;
  danger?: boolean;
  failure: string;
  errors?: ErrorMessages;
  action: () => Promise<unknown>;
};

export type RowMenuItem = PlainItem | ConfirmItem;

export function RowMenu({
  label,
  items,
}: {
  label: string;
  items: RowMenuItem[];
}) {
  const [open, setOpen] = useState(false);
  const [asked, setAsked] = useState<ConfirmItem | null>(null);
  const { pending, error, run, touch } = useWrite();

  async function confirm(item: ConfirmItem) {
    const result = await run(item.action, item.failure, item.errors);
    if (result.ok) setOpen(false);
  }

  return (
    <>
      <ActionMenu
        label={label}
        items={items.map((item) =>
          'onSelect' in item
            ? item
            : {
                label: item.label,
                danger: item.danger ?? true,
                onSelect: () => {
                  touch();
                  setAsked(item);
                  setOpen(true);
                },
              },
        )}
      />
      {asked && (
        <ConfirmDialog
          open={open}
          title={asked.title}
          description={asked.description}
          confirmLabel={asked.confirmLabel}
          danger={asked.danger}
          pending={pending}
          error={error}
          onConfirm={() => void confirm(asked)}
          onCancel={() => setOpen(false)}
        />
      )}
    </>
  );
}
