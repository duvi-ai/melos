'use client';

import { useState, type ReactNode } from 'react';

import { useWrite } from '@/shared/lib/use-write';
import { ConfirmDialog } from '../overlay/ConfirmDialog';
import type { ButtonVariant } from './Button';
import { IconButton } from './IconButton';
import { PanelButton } from './PanelButton';
import type { ErrorMessages } from '@/shared/lib/use-request';

export function ConfirmButton({
  children,
  label,
  variant = 'quiet',
  size = 'small',
  title,
  description,
  confirmLabel,
  failure,
  errors,
  action,
  onDone,
}: {
  children: ReactNode;
  label?: string;
  variant?: ButtonVariant;
  size?: 'default' | 'small';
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

  function ask() {
    touch();
    setOpen(true);
  }

  return (
    <>
      {label ? (
        <IconButton label={label} onClick={ask}>
          {children}
        </IconButton>
      ) : (
        <PanelButton variant={variant} size={size} onClick={ask}>
          {children}
        </PanelButton>
      )}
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
