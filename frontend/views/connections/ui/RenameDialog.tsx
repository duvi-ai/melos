'use client';

import { useId, useState } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { FormField } from '@/shared/ui/form/FormField';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';

export function RenameDialog({
  path,
  name: before,
  onClose,
}: {
  path: string;
  name: string;
  onClose: () => void;
}) {
  const id = useId();
  const [name, setName] = useState(before);
  const { pending, error, run, touch } = useWrite();

  async function save() {
    const result = await run(
      () => apiFetch(path, { method: 'PATCH', body: JSON.stringify({ name }) }),
      'Unable to rename this coding agent. Try again.',
    );
    if (result.ok) onClose();
  }

  return (
    <FormDialog
      title="Rename coding agent"
      submitLabel="Save"
      pending={pending}
      error={error}
      onSubmit={save}
      onClose={onClose}
    >
      <FormField
        id={id}
        label="Name"
        type="text"
        maxLength={80}
        value={name}
        onChange={(value) => {
          setName(value);
          touch();
        }}
      />
    </FormDialog>
  );
}
