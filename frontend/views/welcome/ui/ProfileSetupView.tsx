'use client';

import { useState, type FormEvent } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell } from '@/widgets/auth-shell';
import { SignOutButton } from './SignOutButton';

export function ProfileSetupView({
  organizationId,
  personId,
  initialName,
}: {
  organizationId: string;
  personId: string;
  initialName: string;
}) {
  const [name, setName] = useState(initialName);
  const [jobTitle, setJobTitle] = useState('');
  const { pending, error, run, touch } = useWrite();

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(async () => {
      await apiFetch('/me', {
        method: 'PATCH',
        body: JSON.stringify({ name }),
      });
      await apiFetch(`/organizations/${organizationId}/members/${personId}`, {
        method: 'PATCH',
        body: JSON.stringify({ job_title: jobTitle }),
      });
    }, 'Unable to save your details. Try again.');
  }

  return (
    <AuthShell
      title="Tell us about you"
      lede="Your team sees your name and job beside your posts."
      alt={<SignOutButton />}
    >
      <Form onSubmit={save}>
        <FormField
          id="person-name"
          label="Your name"
          type="text"
          autoComplete="name"
          placeholder="Riya Sharma"
          maxLength={80}
          value={name}
          onChange={(value) => {
            setName(value);
            touch();
          }}
        />
        <FormField
          id="person-job"
          label="Your job"
          type="text"
          autoComplete="organization-title"
          placeholder="Product manager"
          maxLength={80}
          value={jobTitle}
          onChange={(value) => {
            setJobTitle(value);
            touch();
          }}
        />
        {error && <FormError message={error} />}
        <SubmitButton pending={pending}>Continue</SubmitButton>
      </Form>
    </AuthShell>
  );
}
