'use client';

import { useId, useState } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { FormField } from '@/shared/ui/form/FormField';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';

export function TeamDialog({
  organizationId,
  onClose,
}: {
  organizationId: string;
  onClose: () => void;
}) {
  const id = useId();
  const [name, setName] = useState('');
  const { pending, error, run, touch } = useWrite();

  async function add() {
    const result = await run(
      () =>
        apiFetch(`/organizations/${organizationId}/teams`, {
          method: 'POST',
          body: JSON.stringify({ name }),
        }),
      'Unable to add this team. Try again.',
    );
    if (result.ok) onClose();
  }

  return (
    <FormDialog
      title="Add a team"
      submitLabel="Add team"
      pending={pending}
      error={error}
      onSubmit={add}
      onClose={onClose}
    >
      <FormField
        id={id}
        label="Name"
        type="text"
        placeholder="Marketing"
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
