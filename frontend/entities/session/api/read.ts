import 'server-only';

import { cookies } from 'next/headers';
import { cache } from 'react';

import { isApiError } from '@/shared/api/api-error';
import { publicUrl } from '@/shared/config/env';
import { fetchAsPerson } from '@/shared/session';
import type { Me, MyOrganization, Organization } from '../model/types';

const ORGANIZATION_COOKIE = 'melos_organization_id';
const ORGANIZATION_MAX_AGE = 60 * 60 * 24 * 30;

export type Current = { me: Me; organization: MyOrganization | null };

export const readCurrent = cache(async (): Promise<Current | null> => {
  try {
    const me = await fetchAsPerson<Me>('/me');
    const chosen = (await cookies()).get(ORGANIZATION_COOKIE)?.value;
    const organization =
      me.organizations.find(({ id }) => id === chosen) ??
      me.organizations[0] ??
      null;
    return { me, organization };
  } catch (error) {
    if (isApiError(error) && error.isUnauthorized) return null;
    throw error;
  }
});

export function readOrganization(id: string): Promise<Organization> {
  return fetchAsPerson(`/organizations/${id}`);
}

export async function writeCurrentOrganization(id: string): Promise<void> {
  (await cookies()).set(ORGANIZATION_COOKIE, id, {
    httpOnly: true,
    secure: publicUrl().startsWith('https://'),
    sameSite: 'lax',
    path: '/',
    maxAge: ORGANIZATION_MAX_AGE,
  });
}

export async function clearCurrentOrganization(): Promise<void> {
  (await cookies()).delete(ORGANIZATION_COOKIE);
}
