'use client';

import { useState, type FormEvent } from 'react';

import { createOrganization } from '@/features/auth';
import { useWrite } from '@/shared/lib/use-write';
import { Melos } from '@/shared/ui/brand/Melos';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell } from '@/widgets/auth-shell';
import { SignOutButton } from './SignOutButton';

export function WelcomeView() {
  const [name, setName] = useState('');
  const { pending, error, run, touch } = useWrite();

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(
      () => createOrganization(name),
      'Unable to create the organization. Try again.',
    );
  }

  return (
    <AuthShell
      badge={<Melos act="sign" text={name.trim()} />}
      title="Create your organization"
      lede="It's where your team's posts and updates live."
      alt={<SignOutButton />}
    >
      <Form onSubmit={create}>
        <FormField
          id="organization-name"
          label="Name"
          type="text"
          autoComplete="organization"
          placeholder="Acme"
          maxLength={80}
          value={name}
          onChange={(value) => {
            setName(value);
            touch();
          }}
        />
        {error && <FormError message={error} />}
        <SubmitButton pending={pending}>Create organization</SubmitButton>
      </Form>
    </AuthShell>
  );
}
