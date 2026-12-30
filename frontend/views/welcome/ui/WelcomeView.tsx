'use client';

import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';

import { createOrganization, signOut } from '@/features/auth/server';
import { Button } from '@/shared/ui/action/Button';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell } from '@/widgets/auth-shell';

export function WelcomeView() {
  const router = useRouter();
  const [name, setName] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setPending(true);
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
    const result = await createOrganization(name, tz);
    setPending(false);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    router.refresh();
  }

  return (
    <AuthShell
      title="Create your organization"
      lede="Name the workspace your team will share."
      alt={
        <Button
          variant="quiet"
          size="small"
          type="button"
          onClick={() => void signOut()}
        >
          Sign out
        </Button>
      }
    >
      <Form onSubmit={(event) => void onSubmit(event)}>
        <FormField
          id="org-name"
          label="Organization name"
          type="text"
          placeholder="Acme"
          maxLength={80}
          value={name}
          onChange={(value) => {
            setName(value);
            if (error) setError(null);
          }}
        />
        {error && <FormError message={error} />}
        <SubmitButton pending={pending}>Create organization</SubmitButton>
      </Form>
    </AuthShell>
  );
}
