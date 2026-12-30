import { readCurrent } from '@/entities/session/server';
import { ProfileView } from '@/views/profile';

export default async function ProfilePage() {
  const current = await readCurrent();
  return current && <ProfileView email={current.me.email} />;
}
