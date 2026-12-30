import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { localTimeZone } from '@/shared/lib/time-zone';
import { chooseOrganization } from '../server';

export async function createOrganization(name: string): Promise<void> {
  const { id } = await apiFetch<Organization>('/organizations', {
    method: 'POST',
    body: JSON.stringify({ name, time_zone: localTimeZone() }),
  });
  await chooseOrganization(id);
}
