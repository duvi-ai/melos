'use client';

import { useRouter } from 'next/navigation';
import { useId, useState } from 'react';

import { launchesPath, type Launch } from '@/entities/launch';
import { updatesPath, type UpdatePage } from '@/entities/update';
import { apiFetch } from '@/shared/api/browser';
import { useRequest } from '@/shared/lib/use-request';
import { DayButton } from '@/shared/ui/field/DayButton';
import { Field } from '@/shared/ui/field/Field';
import { Input } from '@/shared/ui/field/Input';
import { Textarea } from '@/shared/ui/field/Textarea';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';
import {
  FACTS_HINT,
  FILLED_HINT,
  MOST_FACTS,
  MOST_NAME,
} from '../model/limits';

const MOST_SUGGESTED = 5;

export function NewLaunchDialog({
  organizationId,
  today,
  onClose,
}: {
  organizationId: string;
  today: string;
  onClose: () => void;
}) {
  const id = useId();
  const router = useRouter();
  const [name, setName] = useState('');
  const [day, setDay] = useState(today);
  const [facts, setFacts] = useState('');
  const [found, setFound] = useState('');
  const { pending, error, run, clear } = useRequest();

  async function suggestFacts() {
    const query = name.trim();
    if (!query || facts) return;
    const path = updatesPath(organizationId, {
      query,
      featureId: null,
      personId: null,
      days: null,
      from: null,
    });
    const page = await apiFetch<UpdatePage>(path).catch(() => null);
    const headlines = page?.updates
      .slice(0, MOST_SUGGESTED)
      .map(({ headline }) => headline);
    if (!headlines?.length) return;
    setFound(headlines.join('\n'));
    setFacts((typed) => typed || headlines.join('\n'));
  }

  async function plan() {
    const result = await run(
      () =>
        apiFetch<Launch>(launchesPath(organizationId), {
          method: 'POST',
          body: JSON.stringify({ name, day, facts }),
        }),
      'Unable to add the launch. Try again.',
    );
    if (!result.ok) return;
    onClose();
    router.push(`/launches/${result.value.id}`);
  }

  return (
    <FormDialog
      title="New launch"
      submitLabel="Plan the posts"
      pending={pending}
      error={error}
      onSubmit={plan}
      onClose={onClose}
    >
      <Field label="Name" htmlFor={`${id}-name`}>
        <Input
          id={`${id}-name`}
          autoComplete="off"
          required
          maxLength={MOST_NAME}
          value={name}
          onBlur={() => void suggestFacts()}
          onChange={(event) => {
            setName(event.target.value);
            clear();
          }}
        />
      </Field>
      <Field label="Day" htmlFor={`${id}-day`}>
        <DayButton
          framed
          id={`${id}-day`}
          value={day}
          min={today}
          onPick={setDay}
        />
      </Field>
      <Field
        label="What’s true about it"
        htmlFor={`${id}-facts`}
        hint={facts && facts === found ? FILLED_HINT : FACTS_HINT}
      >
        <Textarea
          id={`${id}-facts`}
          rows={5}
          required
          maxLength={MOST_FACTS}
          placeholder="What it does, for whom, and what it costs"
          value={facts}
          onChange={(event) => {
            setFacts(event.target.value);
            clear();
          }}
        />
      </Field>
    </FormDialog>
  );
}
