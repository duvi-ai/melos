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
import { Melos } from '@/shared/ui/brand/Melos';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell } from '@/widgets/auth-shell';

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
      badge={<Melos act="key" />}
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
  const [step, setStep] = useState<'mail' | 'leave' | 'sent'>('mail');
  const { pending, error, run, clear } = useRequest();

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await run(
      async () => unpack(await requestSignInLink(email, nextPath)),
      'Unable to send a sign-in link. Try again.',
    );
    if (result.ok) setStep('leave');
  }

  const melos = <Melos act={step} onLeft={() => setStep('sent')} />;

  if (step === 'sent')
    return (
      <AuthShell
        badge={melos}
        title="Check your email"
        lede={`If ${email} has an account, a sign-in link is on its way. It works once, for 15 minutes.\nNo email? Melos is by invitation, so ask someone on your team to invite you.`}
        alt={
          <Button variant="quiet" size="small" onClick={() => setStep('mail')}>
            Use another email
          </Button>
        }
      />
    );

  return (
    <AuthShell
      badge={melos}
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
        <SubmitButton pending={pending || step === 'leave'}>
          Send sign-in link
        </SubmitButton>
      </Form>
    </AuthShell>
  );
}
