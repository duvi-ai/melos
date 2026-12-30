'use client';

import { useState, type ReactNode } from 'react';

import { useWrite } from '@/shared/lib/use-write';
import { ConfirmDialog } from '../overlay/ConfirmDialog';
import type { ButtonVariant } from './Button';
import { PanelButton } from './PanelButton';
import type { ErrorMessages } from '@/shared/lib/use-request';

export function ConfirmButton({
  children,
  variant = 'quiet',
  title,
  description,
  confirmLabel,
  failure,
  errors,
  action,
  onDone,
}: {
  children: ReactNode;
  variant?: ButtonVariant;
  title: string;
  description: string;
  confirmLabel: string;
  failure: string;
  errors?: ErrorMessages;
  action: () => Promise<unknown>;
  onDone?: () => void;
}) {
  const [open, setOpen] = useState(false);
  const { pending, error, run, touch } = useWrite();

  async function confirm() {
    const result = await run(action, failure, errors);
    if (!result.ok) return;
    setOpen(false);
    onDone?.();
  }

  return (
    <>
      <PanelButton
        variant={variant}
        size="small"
        onClick={() => {
          touch();
          setOpen(true);
        }}
      >
        {children}
      </PanelButton>
      <ConfirmDialog
        open={open}
        title={title}
        description={description}
        confirmLabel={confirmLabel}
        pending={pending}
        error={error}
        onConfirm={() => void confirm()}
        onCancel={() => setOpen(false)}
      />
    </>
  );
}
