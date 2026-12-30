'use client';

import Link from 'next/link';
import { useState, type FormEvent } from 'react';

import type { ActionResult } from '@/shared/api/action';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { Button } from '@/shared/ui/action/Button';
import { Field } from '@/shared/ui/field/Field';
import { Select } from '@/shared/ui/field/Select';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell, StatusBadge, StatusNote } from '@/widgets/auth-shell';
import type { AgentRequest } from '../model/types';

const THIS_COMPUTER = ['localhost', '127.0.0.1', '::1'];

export function ConnectView({
  path,
  request,
}: {
  path: string;
  request: ActionResult<AgentRequest>;
}) {
  if (!request.ok)
    return (
      <Unable
        reason={`${request.message}. Go back to your coding agent and connect again.`}
      />
    );
  if (request.data.organizations.length === 0)
    return (
      <Unable reason="You aren't in an organization yet. Make or join one, then connect again." />
    );
  return <Answer path={path} request={request.data} />;
}

function Answer({ path, request }: { path: string; request: AgentRequest }) {
  const { client_name, client_host, redirect_host, organizations } = request;
  const [organizationId, setOrganizationId] = useState(organizations[0].id);
  const [answer, setAnswer] = useState<'allow' | 'cancel' | null>(null);
  const { error, run } = useRequest();

  async function send(chosen: 'allow' | 'cancel') {
    setAnswer(chosen);
    const result = await run(
      () =>
        apiFetch<{ redirect_to: string }>(path, {
          method: 'POST',
          body: JSON.stringify({
            organization_id: chosen === 'allow' ? organizationId : null,
          }),
        }),
      'Unable to answer this request. Try again.',
    );
    if (result.ok) window.location.assign(result.value.redirect_to);
    else setAnswer(null);
  }

  function allow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!answer) void send('allow');
  }

  return (
    <AuthShell
      title={`Connect ${client_name}`}
      lede={`An agent from ${client_host} asks to work as you.`}
    >
      <Form onSubmit={allow}>
        <Field label="Organization" htmlFor="organization">
          <Select
            id="organization"
            value={organizationId}
            disabled={answer !== null}
            onChange={(event) => setOrganizationId(event.target.value)}
          >
            {organizations.map(({ id, name }) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </Select>
        </Field>
        <StatusNote>
          It can send updates in your name, and read everyone&apos;s updates and
          features. It can&apos;t see chats or notes, write posts, invite people
          or change settings.
        </StatusNote>
        <StatusNote>
          {THIS_COMPUTER.includes(redirect_host)
            ? `Next you go back to a program on this computer (${redirect_host}). Allow this only if you just started it yourself.`
            : `Next you go to ${redirect_host}.`}
        </StatusNote>
        {error && <FormError message={error} />}
        <SubmitButton pending={answer === 'allow'}>Allow</SubmitButton>
        <Button
          size="large"
          block
          pending={answer === 'cancel'}
          onClick={() => {
            if (!answer) void send('cancel');
          }}
        >
          Cancel
        </Button>
      </Form>
    </AuthShell>
  );
}

function Unable({ reason }: { reason: string }) {
  return (
    <AuthShell
      badge={<StatusBadge tone="danger" />}
      title="Unable to connect"
      lede={reason}
      alt={<Link href="/">Go to Melos</Link>}
    />
  );
}
