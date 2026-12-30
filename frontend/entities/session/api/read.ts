import 'server-only';

import { cookies } from 'next/headers';

import { ApiError } from '@/shared/api/api-error';
import { cursorQuery } from '@/shared/api/cursor';
import { isErrorEnvelope, isSuccessEnvelope } from '@/shared/api/envelope';
import { callBackend } from '@/shared/api/upstream';
import { publicUrl } from '@/shared/config/env';
import { readSession } from '@/shared/session';
import type {
  InviteList,
  Me,
  MemberPage,
  MyOrganization,
  Organization,
  TeamList,
} from '../model/types';

export const ORG_COOKIE = 'melos_organization_id';
const ORG_COOKIE_MAX_AGE = 60 * 60 * 24 * 30;

async function fetchBackend<T>(path: string, token: string): Promise<T> {
  const response = await callBackend(path, { token });
  const body: unknown = await response.json().catch(() => null);
  if (isErrorEnvelope(body)) {
    throw new ApiError(
      body.error.code,
      body.error.message,
      response.status,
      body.error.rid,
    );
  }
  if (!response.ok || !isSuccessEnvelope<T>(body)) {
    throw new ApiError(
      'UNEXPECTED_RESPONSE',
      'Unable to load data. Try again.',
      response.status,
      '',
    );
  }
  return body.data;
}

export async function readMe(): Promise<Me | null> {
  const session = await readSession();
  if (!session) return null;
  try {
    return await fetchBackend<Me>('/me', session.token);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export async function readCurrentOrgId(): Promise<string | null> {
  return (await cookies()).get(ORG_COOKIE)?.value ?? null;
}

export async function writeCurrentOrgId(organizationId: string): Promise<void> {
  (await cookies()).set(ORG_COOKIE, organizationId, {
    httpOnly: true,
    secure: publicUrl().startsWith('https://'),
    sameSite: 'lax',
    path: '/',
    maxAge: ORG_COOKIE_MAX_AGE,
  });
}

export async function clearCurrentOrgId(): Promise<void> {
  (await cookies()).delete(ORG_COOKIE);
}

export function pickCurrentOrg(
  organizations: MyOrganization[],
  preferredId: string | null,
): MyOrganization | null {
  if (organizations.length === 0) return null;
  if (preferredId) {
    const matched = organizations.find((org) => org.id === preferredId);
    if (matched) return matched;
  }
  return organizations[0];
}

export async function readOrganization(
  organizationId: string,
): Promise<Organization | null> {
  const session = await readSession();
  if (!session) return null;
  try {
    return await fetchBackend<Organization>(
      `/organizations/${encodeURIComponent(organizationId)}`,
      session.token,
    );
  } catch (error) {
    if (
      error instanceof ApiError &&
      (error.status === 401 || error.status === 404)
    )
      return null;
    throw error;
  }
}

export async function readMembers(
  organizationId: string,
  options: { query?: string; teamId?: string; limit?: number } = {},
): Promise<MemberPage> {
  const session = await readSession();
  if (!session) {
    return { members: [], has_more: false, next_offset_id: null };
  }
  const search = cursorQuery({
    limit: options.limit ?? 25,
    params: {
      query: options.query || undefined,
      team_id: options.teamId || undefined,
    },
  });
  return fetchBackend<MemberPage>(
    `/organizations/${encodeURIComponent(organizationId)}/members${search}`,
    session.token,
  );
}

export async function readTeams(organizationId: string): Promise<TeamList> {
  const session = await readSession();
  if (!session) return { teams: [] };
  return fetchBackend<TeamList>(
    `/organizations/${encodeURIComponent(organizationId)}/teams`,
    session.token,
  );
}

export async function readInvites(organizationId: string): Promise<InviteList> {
  const session = await readSession();
  if (!session) return { invites: [] };
  try {
    return await fetchBackend<InviteList>(
      `/organizations/${encodeURIComponent(organizationId)}/invites`,
      session.token,
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 403)
      return { invites: [] };
    throw error;
  }
}
