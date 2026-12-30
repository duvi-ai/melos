'use client';

import { useLayoutEffect, useRef, type FormEvent, type ReactNode } from 'react';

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
  aside,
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
  aside?: ReactNode;
  onSubmit: () => Promise<void>;
  onClose: () => void;
  children: ReactNode;
}) {
  const form = useRef<HTMLFormElement>(null);

  useLayoutEffect(() => {
    form.current
      ?.querySelector<HTMLElement>('input, select, textarea')
      ?.focus({ preventScroll: true });
  }, []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void onSubmit();
  }

  function close() {
    if (!pending) onClose();
  }

  return (
    <Modal open title={title} description={description} onClose={close}>
      <form ref={form} className={formStyles.form} onSubmit={submit}>
        {children}
        {error && <FormError message={error} />}
        <div className={formStyles.actions}>
          {aside && <span className={formStyles.aside}>{aside}</span>}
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
