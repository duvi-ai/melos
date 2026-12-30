'use client';

import { useId, useState } from 'react';

import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { FormField } from '@/shared/ui/form/FormField';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';

export function RenameOrganization({
  organization,
}: {
  organization: Organization;
}) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <PanelButton size="small" onClick={() => setOpen(true)}>
        Rename
      </PanelButton>
      <OverlayPresence>
        {open && (
          <RenameDialog
            organization={organization}
            onClose={() => setOpen(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}

function RenameDialog({
  organization,
  onClose,
}: {
  organization: Organization;
  onClose: () => void;
}) {
  const id = useId();
  const [name, setName] = useState(organization.name);
  const { pending, error, run, touch } = useWrite();

  async function save() {
    const result = await run(
      () =>
        apiFetch(`/organizations/${organization.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ name }),
        }),
      'Unable to rename the organization. Try again.',
    );
    if (result.ok) onClose();
  }

  return (
    <FormDialog
      title="Rename organization"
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
