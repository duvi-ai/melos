'use client';

import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';

import { signOut } from '@/features/auth/server';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Button } from '@/shared/ui/action/Button';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { SubmitButton } from '@/shared/ui/form/SubmitButton';
import { AuthShell } from '@/widgets/auth-shell';

export function ProfileSetupView({
  organizationId,
  userId,
  initialName,
}: {
  organizationId: string;
  userId: string;
  initialName: string;
}) {
  const router = useRouter();
  const write = useWrite();
  const [name, setName] = useState(initialName);
  const [jobTitle, setJobTitle] = useState('');

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    const trimmedJob = jobTitle.trim();
    if (!trimmedName || !trimmedJob) return;
    const result = await write.run(async () => {
      await apiFetch('/me', {
        method: 'PATCH',
        body: JSON.stringify({ name: trimmedName }),
      });
      await apiFetch(
        `/organizations/${encodeURIComponent(organizationId)}/members/${encodeURIComponent(userId)}`,
        {
          method: 'PATCH',
          body: JSON.stringify({ job_title: trimmedJob }),
        },
      );
    }, 'Unable to save your details. Try again.');
    if (result.ok) router.refresh();
  }

  return (
    <AuthShell
      title="Tell us about you"
      lede="Add your name and role so your team recognizes you."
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
          id="profile-name"
          label="Your name"
          type="text"
          placeholder="Riya Sharma"
          maxLength={80}
          value={name}
          onChange={(value) => {
            setName(value);
            write.touch();
          }}
        />
        <FormField
          id="profile-job"
          label="Your job"
          type="text"
          placeholder="Product manager"
          maxLength={80}
          value={jobTitle}
          onChange={(value) => {
            setJobTitle(value);
            write.touch();
          }}
        />
        {write.error && <FormError message={write.error} />}
        <SubmitButton pending={write.pending}>Continue</SubmitButton>
      </Form>
    </AuthShell>
  );
}
