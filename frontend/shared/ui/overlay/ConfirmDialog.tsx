'use client';

import { PanelButton } from '../action/PanelButton';
import formStyles from '../form/AccountEdit.module.css';
import { FormError } from '../form/FormError';
import { Modal } from './Modal';

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  cancelLabel = 'Cancel',
  pending = false,
  error = null,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  cancelLabel?: string;
  pending?: boolean;
  error?: string | null;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return (
    <Modal
      open={open}
      title={title}
      description={description}
      onClose={() => {
        if (!pending) onCancel();
      }}
    >
      <div className={formStyles.form}>
        {error && <FormError message={error} />}
        <div className={formStyles.actions}>
          <PanelButton disabled={pending} onClick={onCancel}>
            {cancelLabel}
          </PanelButton>
          <PanelButton
            variant="destructive"
            pending={pending}
            onClick={onConfirm}
          >
            {confirmLabel}
          </PanelButton>
        </div>
      </div>
    </Modal>
  );
}
