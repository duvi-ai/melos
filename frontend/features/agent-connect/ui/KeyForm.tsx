'use client';

import { useId, useState, type FormEvent } from 'react';

import type { CreatedConnection } from '@/entities/connection';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { Field } from '@/shared/ui/field/Field';
import { Input } from '@/shared/ui/field/Input';
import { FormError } from '@/shared/ui/form/FormError';
import styles from './connect.module.css';

export function KeyForm({
  organizationId,
  suggestion,
  onCreated,
}: {
  organizationId: string;
  suggestion: string;
  onCreated: (key: string) => void;
}) {
  const id = useId();
  const [name, setName] = useState('');
  const { pending, error, run, touch } = useWrite();

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await run(
      () =>
        apiFetch<CreatedConnection>(
          `/organizations/${organizationId}/connections`,
          { method: 'POST', body: JSON.stringify({ name }) },
        ),
      'Unable to create a key. Try again.',
    );
    if (result.ok) onCreated(result.value.key);
  }

  return (
    <form className={styles.form} onSubmit={(event) => void create(event)}>
      <Field
        label="Name of the key"
        htmlFor={id}
        hint="For a server without a browser, or an agent that can't sign in."
      >
        <Input
          id={id}
          required
          maxLength={80}
          autoComplete="off"
          placeholder={`${suggestion} on my laptop`}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
            touch();
          }}
        />
      </Field>
      {error && <FormError message={error} />}
      <div>
        <PanelButton type="submit" variant="primary" pending={pending}>
          Create key
        </PanelButton>
      </div>
    </form>
  );
}
