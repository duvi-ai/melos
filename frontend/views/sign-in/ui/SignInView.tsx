'use client';

import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';

import {
  completeSignIn,
  forgetHashToken,
  requestSignInLink,
  useHashToken,
} from '@/features/auth';
import { unpack } from '@/shared/api/action';
import { useRequest } from '@/shared/lib/use-request';
import { Button } from '@/shared/ui/action/Button';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell, StatusBadge } from '@/widgets/auth-shell';

export function SignInView({ nextPath }: { nextPath: string | null }) {
  const token = useHashToken();
  return token ? (
    <ConfirmSignIn key={token} token={token} />
  ) : (
    <RequestLink nextPath={nextPath} />
  );
}

function ConfirmSignIn({ token }: { token: string }) {
  const router = useRouter();
  const { pending, error, run } = useRequest();

  async function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await run(
      async () => unpack(await completeSignIn(token)),
      'Unable to sign in. Try again.',
    );
    if (!result.ok) return;
    forgetHashToken();
    router.replace(result.value);
  }

  return (
    <AuthShell
      title="Sign in to Melos"
      lede="One press and you're in."
      alt={
        error && (
          <Button variant="quiet" size="small" onClick={forgetHashToken}>
            Send a new link
          </Button>
        )
      }
    >
      <Form onSubmit={(event) => void confirm(event)}>
        {error && <FormError message={error} />}
        <SubmitButton pending={pending}>Sign in</SubmitButton>
      </Form>
    </AuthShell>
  );
}

function RequestLink({ nextPath }: { nextPath: string | null }) {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const { pending, error, run, clear } = useRequest();

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await run(
      async () => unpack(await requestSignInLink(email, nextPath)),
      'Unable to send a sign-in link. Try again.',
    );
    if (result.ok) setSent(true);
  }

  if (sent)
    return (
      <AuthShell
        badge={<StatusBadge tone="ok" />}
        title="Check your email"
        lede={`If ${email} has an account, a sign-in link is on its way. It works once, for 15 minutes.`}
        alt={
          <Button variant="quiet" size="small" onClick={() => setSent(false)}>
            Use another email
          </Button>
        }
      />
    );

  return (
    <AuthShell
      title="Sign in to Melos"
      lede="We'll email you a link. No password needed."
    >
      <Form onSubmit={(event) => void send(event)}>
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          placeholder="riya@example.com"
          value={email}
          onChange={(value) => {
            setEmail(value);
            clear();
          }}
        />
        {error && <FormError message={error} />}
        <SubmitButton pending={pending}>Send sign-in link</SubmitButton>
      </Form>
    </AuthShell>
  );
}
