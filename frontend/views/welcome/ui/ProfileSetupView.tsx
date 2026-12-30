'use client';

import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { localTimeZone } from '@/shared/lib/time-zone';
import { useWrite } from '@/shared/lib/use-write';
import { Melos } from '@/shared/ui/brand/Melos';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell } from '@/widgets/auth-shell';
import { SignOutButton } from './SignOutButton';

const WELCOME = '/write?welcome';

export function ProfileSetupView({
  organizationId,
  personId,
  initialName,
}: {
  organizationId: string;
  personId: string;
  initialName: string;
}) {
  const router = useRouter();
  const [name, setName] = useState(initialName);
  const [jobTitle, setJobTitle] = useState('');
  const { pending, error, run, touch } = useWrite();

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await run(async () => {
      await apiFetch('/me', {
        method: 'PATCH',
        body: JSON.stringify({ name, time_zone: localTimeZone() }),
      });
      await apiFetch(`/organizations/${organizationId}/members/${personId}`, {
        method: 'PATCH',
        body: JSON.stringify({ job_title: jobTitle }),
      });
    }, 'Unable to save your details. Try again.');
    if (result.ok) router.replace(WELCOME);
  }

  return (
    <AuthShell
      badge={<Melos act="badge" text={name.trim()} />}
      title="Tell us about you"
      lede="Your team sees your name and job beside your posts."
      alt={<SignOutButton />}
    >
      <Form onSubmit={(event) => void save(event)}>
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
