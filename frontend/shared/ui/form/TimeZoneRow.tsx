'use client';

import { useWrite } from '@/shared/lib/use-write';
import { Select } from '../field/Select';
import { FormError } from './FormError';
import { SettingRow, SettingsControl } from '../layout/SettingsSection';

export function TimeZoneRow({
  description,
  value,
  timeZones,
  editable = true,
  save,
}: {
  description: string;
  value: string;
  timeZones: string[];
  editable?: boolean;
  save: (timeZone: string) => Promise<unknown>;
}) {
  const { pending, error, run } = useWrite();

  function change(timeZone: string) {
    void run(
      () => save(timeZone),
      'Unable to change the time zone. Try again.',
    );
  }

  return (
    <>
      <SettingRow label="Time zone" description={description}>
        {editable ? (
          <SettingsControl>
            <Select
              aria-label="Time zone"
              aria-busy={pending || undefined}
              disabled={pending}
              value={value}
              onChange={(event) => change(event.target.value)}
            >
              {timeZones.map((zone) => (
                <option key={zone} value={zone}>
                  {zone.replaceAll('_', ' ')}
                </option>
              ))}
            </Select>
          </SettingsControl>
        ) : (
          value.replaceAll('_', ' ')
        )}
      </SettingRow>
      {error && <FormError message={error} />}
    </>
  );
}
