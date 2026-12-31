'use client';

import { useId, useRef } from 'react';

import { overLimit } from '@/shared/lib/text-limit';
import { useAutosave } from '@/shared/lib/use-autosave';
import { useAutosize } from '@/shared/lib/use-autosize';
import { Input } from '../field/Input';
import { Textarea } from '../field/Textarea';
import { SavedField } from './SavedField';

type SavedTextProps = {
  label: string;
  value: string;
  most: number;
  save: (value: string) => Promise<unknown>;
};

function useText(
  { value, most, save }: SavedTextProps,
  missing: string | null,
) {
  const id = useId();
  const { finish, edit, ...field } = useAutosave(value, save, (text) =>
    text ? overLimit(text, most) : missing,
  );
  return {
    id,
    field,
    control: {
      id,
      value: field.value,
      'aria-invalid': field.error ? true : undefined,
      'aria-describedby': field.error ? `${id}-error` : undefined,
      onChange: (event: { target: { value: string } }) =>
        edit(event.target.value),
      onBlur: () => finish(field.value.trim()),
    },
  };
}

export function SavedInput({
  missing,
  autoComplete,
  ...props
}: SavedTextProps & { missing: string; autoComplete?: string }) {
  const { id, field, control } = useText(props, missing);

  return (
    <SavedField
      id={id}
      label={props.label}
      saves={field.saves}
      error={field.error}
    >
      <Input
        {...control}
        autoComplete={autoComplete}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.nativeEvent.isComposing)
            control.onBlur();
        }}
      />
    </SavedField>
  );
}

export function SavedTextarea({
  placeholder,
  description,
  missing = null,
  ...props
}: SavedTextProps & {
  placeholder: string;
  description?: string;
  missing?: string | null;
}) {
  const { id, field, control } = useText(props, missing);
  const input = useRef<HTMLTextAreaElement>(null);
  useAutosize(input, field.value);

  return (
    <SavedField
      stacked
      id={id}
      label={props.label}
      description={description}
      saves={field.saves}
      error={field.error}
    >
      <Textarea {...control} ref={input} rows={2} placeholder={placeholder} />
    </SavedField>
  );
}
