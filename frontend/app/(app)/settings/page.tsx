import {
  pickCurrentOrg,
  readCurrentOrgId,
  readMe,
  readOrganization,
} from '@/entities/session/server';
import { SessionExpired } from '@/features/auth';
import { SettingsView, timeZoneOptions } from '@/views/settings';

export const dynamic = 'force-dynamic';

export default async function SettingsPage() {
  const me = await readMe();
  if (!me) return <SessionExpired />;

  const currentOrg = pickCurrentOrg(me.organizations, await readCurrentOrgId());
  if (!currentOrg) return null;

  const organization = await readOrganization(currentOrg.id);
  if (!organization) return null;

  return (
    <SettingsView
      key={organization.id}
      organization={organization}
      timeZones={timeZoneOptions(organization.time_zone)}
    />
  );
}
