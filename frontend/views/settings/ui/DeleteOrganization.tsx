'use client';

import { useRouter } from 'next/navigation';
import { useId, useState } from 'react';

import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { FormField } from '@/shared/ui/form/FormField';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';

export function DeleteOrganization({
  organization,
}: {
  organization: Organization;
}) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <PanelButton size="small" variant="danger" onClick={() => setOpen(true)}>
        Delete
      </PanelButton>
      <OverlayPresence>
        {open && (
          <DeleteDialog
            organization={organization}
            onClose={() => setOpen(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}

function DeleteDialog({
  organization,
  onClose,
}: {
  organization: Organization;
  onClose: () => void;
}) {
  const id = useId();
  const router = useRouter();
  const [name, setName] = useState('');
  const { pending, error, run, touch } = useWrite();

  async function remove() {
    const result = await run(
      () =>
        apiFetch(`/organizations/${organization.id}`, {
          method: 'DELETE',
          body: JSON.stringify({ name }),
        }),
      'Unable to delete the organization. Try again.',
    );
    if (result.ok) router.replace('/write');
  }

  return (
    <FormDialog
      title={`Delete ${organization.name}?`}
      description="Every post, update and launch in it is deleted for good, for everyone."
      submitLabel="Delete organization"
      destructive
      disabled={name.trim() !== organization.name}
      pending={pending}
      error={error}
      onSubmit={remove}
      onClose={onClose}
    >
      <FormField
        id={id}
        label={`Type ${organization.name} to delete it`}
        type="text"
        autoComplete="off"
        value={name}
        onChange={(value) => {
          setName(value);
          touch();
        }}
      />
    </FormDialog>
  );
}
