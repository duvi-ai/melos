'use client';

import { useState } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { overLimit } from '@/shared/lib/text-limit';
import { useWrite } from '@/shared/lib/use-write';
import { ConfirmButton } from '@/shared/ui/action/ConfirmButton';
import { Textarea } from '@/shared/ui/field/Textarea';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';

export type TextItem = { id: string; text: string };

export type TextKind = {
  path: string;
  longest: number;
  rows: number;
  thing: string;
  addTitle: string;
  editTitle: string;
  description: string;
};

export function TextDialog({
  kind,
  item,
  onClose,
}: {
  kind: TextKind;
  item: TextItem | null;
  onClose: () => void;
}) {
  const { path, longest, rows, thing, description } = kind;
  const title = item ? kind.editTitle : kind.addTitle;
  const [text, setText] = useState(item?.text ?? '');
  const { pending, error, run, touch } = useWrite();
  const tooLong = overLimit(text, longest);
  const itemPath = item && `${path}/${item.id}`;

  async function save() {
    const result = await run(
      () =>
        apiFetch(itemPath ?? path, {
          method: itemPath ? 'PATCH' : 'POST',
          body: JSON.stringify({ text }),
        }),
      'Unable to save. Your text is still here. Try again.',
    );
    if (result.ok) onClose();
  }

  return (
    <FormDialog
      title={title}
      description={description}
      submitLabel="Save"
      disabled={!text.trim() || Boolean(tooLong)}
      pending={pending}
      error={tooLong ?? error}
      aside={
        itemPath && (
          <ConfirmButton
            variant="danger"
            size="default"
            title={`Delete ${thing}?`}
            description="Melos forgets it. You can't get it back."
            confirmLabel="Delete"
            failure="Unable to delete. Try again."
            action={() => apiFetch(itemPath, { method: 'DELETE' })}
            onDone={onClose}
          >
            Delete
          </ConfirmButton>
        )
      }
      onSubmit={save}
      onClose={onClose}
    >
      <Textarea
        aria-label={title}
        rows={rows}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          touch();
        }}
      />
    </FormDialog>
  );
}
