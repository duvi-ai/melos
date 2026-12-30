'use client';

import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Select } from '@/shared/ui/field/Select';
import { FormError } from '@/shared/ui/form/FormError';
import {
  SettingRow,
  SettingsControl,
} from '@/shared/ui/layout/SettingsSection';

export function TimeZoneRow({
  organization,
  timeZones,
  editable,
}: {
  organization: Organization;
  timeZones: string[];
  editable: boolean;
}) {
  const { pending, error, run } = useWrite();

  function save(timeZone: string) {
    void run(
      () =>
        apiFetch(`/organizations/${organization.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ time_zone: timeZone }),
        }),
      'Unable to change the time zone. Try again.',
    );
  }

  return (
    <>
      <SettingRow
        label="Time zone"
        description="Decides when a day starts and ends"
      >
        {editable ? (
          <SettingsControl>
            <Select
              aria-label="Time zone"
              aria-busy={pending || undefined}
              disabled={pending}
              value={organization.time_zone}
              onChange={(event) => save(event.target.value)}
            >
              {timeZones.map((zone) => (
                <option key={zone} value={zone}>
                  {zone.replaceAll('_', ' ')}
                </option>
              ))}
            </Select>
          </SettingsControl>
        ) : (
          organization.time_zone.replaceAll('_', ' ')
        )}
      </SettingRow>
      {error && <FormError message={error} />}
    </>
  );
}
