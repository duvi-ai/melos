'use client';

import type { FormEvent, ReactNode } from 'react';

import { PanelButton } from '../action/PanelButton';
import formStyles from '../form/AccountEdit.module.css';
import { FormError } from '../form/FormError';
import { Modal } from './Modal';

export function FormDialog({
  title,
  description,
  submitLabel,
  destructive = false,
  disabled = false,
  pending,
  error,
  onSubmit,
  onClose,
  children,
}: {
  title: string;
  description?: string;
  submitLabel: string;
  destructive?: boolean;
  disabled?: boolean;
  pending: boolean;
  error: string | null;
  onSubmit: () => Promise<void>;
  onClose: () => void;
  children: ReactNode;
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void onSubmit();
  }

  function close() {
    if (!pending) onClose();
  }

  return (
    <Modal open title={title} description={description} onClose={close}>
      <form className={formStyles.form} onSubmit={submit}>
        {children}
        {error && <FormError message={error} />}
        <div className={formStyles.actions}>
          <PanelButton disabled={pending} onClick={close}>
            Cancel
          </PanelButton>
          <PanelButton
            type="submit"
            variant={destructive ? 'destructive' : 'primary'}
            disabled={disabled}
            pending={pending}
          >
            {submitLabel}
          </PanelButton>
        </div>
      </form>
    </Modal>
  );
}
