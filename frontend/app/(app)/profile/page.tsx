import { readNotes } from '@/entities/note/server';
import { readProfile, readVoiceSamples } from '@/entities/profile/server';
import { readCurrent } from '@/entities/session/server';
import { timeZoneOptions } from '@/shared/lib/time-zone';
import { ProfileView } from '@/views/profile';

export default async function ProfilePage() {
  const current = await readCurrent();
  if (!current?.organization) return null;

  const { me, organization } = current;
  const [profile, samples, notes] = await Promise.all([
    readProfile(organization.id),
    readVoiceSamples(organization.id),
    readNotes(organization.id),
  ]);

  return (
    <ProfileView
      key={organization.id}
      organizationId={organization.id}
      me={me}
      profile={profile}
      samples={samples}
      notes={notes}
      timeZones={timeZoneOptions(me.time_zone)}
    />
  );
}
