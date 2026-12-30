'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useState, type FormEvent } from 'react';

import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { Button } from '@/shared/ui/action/Button';
import { Callout } from '@/shared/ui/status/Callout';
import { AuthShell, StatusBadge } from '@/widgets/auth-shell';
import { completeSignIn, requestSignInLink } from '@/features/auth/server';
import styles from './SignInForm.module.css';

function readHashToken(): string | null {
  if (typeof window === 'undefined') return null;
  const hash = window.location.hash;
  if (!hash) return null;
  const params = new URLSearchParams(hash.slice(1));
  return params.get('token');
}

export function SignInView({ nextPath }: { nextPath: string | null }) {
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    function openFromHash() {
      const found = readHashToken();
      if (!found) return;
      window.history.replaceState(
        null,
        '',
        `${window.location.pathname}${window.location.search}`,
      );
      queueMicrotask(() => {
        setSent(false);
        setError(null);
        setToken(found);
      });
    }

    openFromHash();
    window.addEventListener('hashchange', openFromHash);
    return () => window.removeEventListener('hashchange', openFromHash);
  }, []);

  async function onRequestLink(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setPending(true);
    const result = await requestSignInLink(email, nextPath);
    setPending(false);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    setSent(true);
  }

  async function onConfirmSignIn() {
    if (!token) return;
    setError(null);
    setPending(true);
    const result = await completeSignIn(token);
    setPending(false);
    if (!result.ok) {
      setError(result.message);
      if (result.code === 'LINK_EXPIRED') setToken(null);
      return;
    }
    router.replace(result.data.redirectTo);
    router.refresh();
  }

  if (token) {
    return (
      <AuthShell
        title="Sign in to Melos"
        lede="Press the button below to finish signing in."
      >
        <div className={styles.stack}>
          {error && <FormError message={error} />}
          <Button
            variant="primary"
            size="large"
            block
            pending={pending}
            type="button"
            onClick={() => void onConfirmSignIn()}
          >
            Sign in
          </Button>
        </div>
      </AuthShell>
    );
  }

  if (sent) {
    return (
      <AuthShell
        badge={<StatusBadge tone="ok" />}
        title="Check your email"
        lede="If that address belongs to a Melos account, a one-time sign-in link is on its way. It expires in 15 minutes."
      >
        <div className={styles.stack}>
          <Callout
            tone="info"
            title="Open the link from your email to sign in."
            detail="You can close this tab."
          />
          <Button
            variant="secondary"
            size="large"
            block
            type="button"
            onClick={() => {
              setSent(false);
              setError(null);
            }}
          >
            Use another email
          </Button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title="Sign in to Melos"
      lede="Enter your work email and we will send you a one-time link."
    >
      <Form onSubmit={(event) => void onRequestLink(event)}>
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          placeholder="riya@example.com"
          value={email}
          onChange={(value) => {
            setEmail(value);
            if (error) setError(null);
          }}
        />
        {error && <FormError message={error} />}
        <SubmitButton pending={pending}>Send sign-in link</SubmitButton>
      </Form>
    </AuthShell>
  );
}
