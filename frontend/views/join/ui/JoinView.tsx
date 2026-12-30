'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState, type FormEvent } from 'react';

import type { InviteLook } from '@/entities/invite';
import { ROLE_LABELS } from '@/entities/session';
import {
  acceptInvite,
  forgetHashToken,
  lookUpInvite,
  useHashToken,
} from '@/features/auth';
import { unpack, type ActionResult } from '@/shared/api/action';
import { useRequest } from '@/shared/lib/use-request';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { Spinner } from '@/shared/ui/status/Spinner';
import { AuthShell, StatusBadge } from '@/widgets/auth-shell';

export function JoinView() {
  const token = useHashToken();
  if (token === undefined) return <Opening />;
  if (token === null)
    return <Unavailable reason="Open the link from your invite email." />;
  return <OpenInvite key={token} token={token} />;
}

function OpenInvite({ token }: { token: string }) {
  const [look, setLook] = useState<ActionResult<InviteLook> | null>(null);

  useEffect(() => {
    let left = false;
    void lookUpInvite(token).then((result) => {
      if (!left) setLook(result);
    });
    return () => {
      left = true;
    };
  }, [token]);

  if (!look) return <Opening />;
  if (!look.ok) return <Unavailable reason={look.message} />;
  return <AcceptInvite token={token} invite={look.data} />;
}

function AcceptInvite({
  token,
  invite,
}: {
  token: string;
  invite: InviteLook;
}) {
  const router = useRouter();
  const { pending, error, run } = useRequest();
  const role = ROLE_LABELS[invite.role].toLowerCase();

  async function accept(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await run(
      async () => unpack(await acceptInvite(token)),
      'Unable to accept this invite. Try again.',
    );
    if (!result.ok) return;
    forgetHashToken();
    router.replace(result.value);
  }

  return (
    <AuthShell
      title={`Join ${invite.organization_name}`}
      lede={`${invite.invited_by_name ?? 'Your team'} invited ${invite.email}. Your role will be ${role}.`}
    >
      <Form onSubmit={(event) => void accept(event)}>
        {error && <FormError message={error} />}
        <SubmitButton
          pending={pending}
        >{`Join ${invite.organization_name}`}</SubmitButton>
      </Form>
    </AuthShell>
  );
}

function Opening() {
  return <AuthShell badge={<Spinner />} title="Opening your invite" />;
}

function Unavailable({ reason }: { reason: string }) {
  return (
    <AuthShell
      badge={<StatusBadge tone="danger" />}
      title="Unable to open this invite"
      lede={reason}
      alt={<Link href="/sign-in">Go to sign in</Link>}
    />
  );
}
