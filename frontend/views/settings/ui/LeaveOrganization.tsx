'use client';

import { useRouter } from 'next/navigation';

import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { ConfirmButton } from '@/shared/ui/action/ConfirmButton';

export function LeaveOrganization({
  organization,
  personId,
}: {
  organization: Organization;
  personId: string;
}) {
  const router = useRouter();

  return (
    <ConfirmButton
      variant="secondary"
      title={`Leave ${organization.name}?`}
      description="You can't open it again unless someone invites you. Your posts stay, your notes and samples are deleted."
      confirmLabel={`Leave ${organization.name}`}
      failure="Unable to leave. Try again."
      errors={{
        LAST_OWNER: "You're the only owner. Make someone else an owner first.",
      }}
      action={() =>
        apiFetch(`/organizations/${organization.id}/members/${personId}`, {
          method: 'DELETE',
        })
      }
      onDone={() => router.replace('/write')}
    >
      Leave
    </ConfirmButton>
  );
}
