'use client';

import { useId, useState } from 'react';

import { useWrite } from '@/shared/lib/use-write';
import { FormField } from '@/shared/ui/form/FormField';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';

export function WordsDialog({
  title,
  description,
  label,
  value,
  most,
  failure,
  save,
  onClose,
}: {
  title: string;
  description?: string;
  label: string;
  value: string;
  most: number;
  failure: string;
  save: (value: string) => Promise<unknown>;
  onClose: () => void;
}) {
  const id = useId();
  const [words, setWords] = useState(value);
  const { pending, error, run, touch } = useWrite();

  async function submit() {
    const result = await run(() => save(words), failure);
    if (result.ok) onClose();
  }

  return (
    <FormDialog
      title={title}
      description={description}
      submitLabel="Save"
      pending={pending}
      error={error}
      onSubmit={submit}
      onClose={onClose}
    >
      <FormField
        id={id}
        label={label}
        type="text"
        autoComplete="off"
        maxLength={most}
        value={words}
        onChange={(text) => {
          setWords(text);
          touch();
        }}
      />
    </FormDialog>
  );
}
