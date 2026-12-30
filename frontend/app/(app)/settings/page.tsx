import { readCurrent, readOrganization } from '@/entities/session/server';
import { timeZoneOptions } from '@/shared/lib/time-zone';
import { SettingsView } from '@/views/settings';

export default async function SettingsPage() {
  const current = await readCurrent();
  if (!current?.organization) return null;

  const organization = await readOrganization(current.organization.id);

  return (
    <SettingsView
      key={organization.id}
      organization={organization}
      personId={current.me.id}
      timeZones={timeZoneOptions(organization.time_zone)}
    />
  );
}
