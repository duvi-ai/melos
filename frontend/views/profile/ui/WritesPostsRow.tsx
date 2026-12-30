'use client';

import { useWrite } from '@/shared/lib/use-write';
import { Switch } from '@/shared/ui/field/Switch';
import { FormError } from '@/shared/ui/form/FormError';
import { SettingRow } from '@/shared/ui/layout/SettingsSection';

const LABEL = 'Write posts for me';

export function WritesPostsRow({
  value,
  save,
}: {
  value: boolean;
  save: (value: boolean) => Promise<unknown>;
}) {
  const { pending, error, run } = useWrite();

  return (
    <>
      <SettingRow
        label={LABEL}
        description={
          value
            ? 'Melos decides what is worth a post, and when. You post it yourself.'
            : 'Melos plans nothing for you. Your updates still help your teammates.'
        }
      >
        <Switch
          label={LABEL}
          checked={value}
          disabled={pending}
          onChange={(next) =>
            void run(() => save(next), 'Unable to change this. Try again.')
          }
        />
      </SettingRow>
      {error && <FormError message={error} />}
    </>
  );
}
