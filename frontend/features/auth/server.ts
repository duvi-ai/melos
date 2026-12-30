'use server';

import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

import type {
  InviteAccept,
  InviteLook,
  Organization,
  SessionData,
} from '@/entities/session';
import {
  clearCurrentOrgId,
  readMe,
  writeCurrentOrgId,
} from '@/entities/session/server';
import { isErrorEnvelope, isSuccessEnvelope } from '@/shared/api/envelope';
import { callBackend } from '@/shared/api/upstream';
import { publicUrl } from '@/shared/config/env';
import { safeNext } from '@/shared/lib/safe-next';
import { clearSession, readSession, writeSession } from '@/shared/session';

const NEXT_COOKIE = 'melos_next';
const NEXT_MAX_AGE = 60 * 15;

export type ActionResult<T = undefined> =
  { ok: true; data: T } | { ok: false; code: string; message: string };

async function readError(
  response: Response,
  fallback: string,
): Promise<{ ok: false; code: string; message: string }> {
  const body: unknown = await response.json().catch(() => null);
  if (isErrorEnvelope(body)) {
    return { ok: false, code: body.error.code, message: body.error.message };
  }
  return { ok: false, code: 'UNEXPECTED_RESPONSE', message: fallback };
}

export async function requestSignInLink(
  email: string,
  nextPath: string | null,
): Promise<ActionResult> {
  const response = await callBackend('/auth/links', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email }),
  });
  if (response.status !== 204) {
    return readError(response, 'Unable to send a sign-in link. Try again.');
  }
  const safe = safeNext(nextPath);
  const jar = await cookies();
  if (safe) {
    jar.set(NEXT_COOKIE, safe, {
      httpOnly: true,
      secure: publicUrl().startsWith('https://'),
      sameSite: 'lax',
      path: '/',
      maxAge: NEXT_MAX_AGE,
    });
  } else {
    jar.delete(NEXT_COOKIE);
  }
  return { ok: true, data: undefined };
}

export async function completeSignIn(
  token: string,
): Promise<ActionResult<{ redirectTo: string }>> {
  const response = await callBackend('/auth/sessions', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ token }),
  });
  if (!response.ok) {
    return readError(response, 'Unable to sign in. Request a new link.');
  }
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<SessionData>(body)) {
    return {
      ok: false,
      code: 'UNEXPECTED_RESPONSE',
      message: 'Unable to sign in. Try again.',
    };
  }
  await writeSession({
    token: body.data.token,
    userId: body.data.user.id,
    expiresAt: Date.parse(body.data.expires_at),
  });
  const jar = await cookies();
  const nextRaw = jar.get(NEXT_COOKIE)?.value ?? null;
  jar.delete(NEXT_COOKIE);
  const redirectTo = safeNext(nextRaw) ?? '/write';
  return { ok: true, data: { redirectTo } };
}

export async function lookUpInvite(
  token: string,
): Promise<ActionResult<InviteLook>> {
  const response = await callBackend('/invites/look', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ token }),
  });
  if (!response.ok) {
    return readError(response, 'This invite is no longer valid.');
  }
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<InviteLook>(body)) {
    return {
      ok: false,
      code: 'UNEXPECTED_RESPONSE',
      message: 'Unable to open this invite. Try again.',
    };
  }
  return { ok: true, data: body.data };
}

export async function acceptInvite(
  token: string,
): Promise<ActionResult<{ redirectTo: string }>> {
  const response = await callBackend('/invites/accept', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ token }),
  });
  if (!response.ok) {
    return readError(response, 'Unable to accept this invite.');
  }
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<InviteAccept>(body)) {
    return {
      ok: false,
      code: 'UNEXPECTED_RESPONSE',
      message: 'Unable to accept this invite. Try again.',
    };
  }
  await writeSession({
    token: body.data.token,
    userId: body.data.user.id,
    expiresAt: Date.parse(body.data.expires_at),
  });
  await writeCurrentOrgId(body.data.organization.id);
  return { ok: true, data: { redirectTo: '/write' } };
}

export async function signOut(): Promise<void> {
  const session = await readSession();
  if (session) {
    await callBackend('/auth/sessions/current', {
      method: 'DELETE',
      token: session.token,
    }).catch(() => undefined);
  }
  await clearSession();
  await clearCurrentOrgId();
  redirect('/sign-in');
}

export async function clearEndedSession(nextPath?: string): Promise<void> {
  await clearSession();
  await clearCurrentOrgId();
  const safe = safeNext(nextPath);
  redirect(safe ? `/sign-in?next=${encodeURIComponent(safe)}` : '/sign-in');
}

export async function switchOrganization(
  organizationId: string,
): Promise<ActionResult> {
  const me = await readMe();
  if (!me) {
    return { ok: false, code: 'UNAUTHORIZED', message: 'Sign in again.' };
  }
  const allowed = me.organizations.some((org) => org.id === organizationId);
  if (!allowed) {
    return {
      ok: false,
      code: 'ORGANIZATION_NOT_FOUND',
      message: 'Organization not found.',
    };
  }
  await writeCurrentOrgId(organizationId);
  return { ok: true, data: undefined };
}

export async function createOrganization(
  name: string,
  timeZone: string,
): Promise<ActionResult<Organization>> {
  const session = await readSession();
  if (!session) {
    return { ok: false, code: 'UNAUTHORIZED', message: 'Sign in again.' };
  }
  const response = await callBackend('/organizations', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    token: session.token,
    body: JSON.stringify({ name, time_zone: timeZone }),
  });
  if (!response.ok) {
    return readError(response, 'Unable to create organization. Try again.');
  }
  const body: unknown = await response.json().catch(() => null);
  if (!isSuccessEnvelope<Organization>(body)) {
    return {
      ok: false,
      code: 'UNEXPECTED_RESPONSE',
      message: 'Unable to create organization. Try again.',
    };
  }
  await writeCurrentOrgId(body.data.id);
  return { ok: true, data: body.data };
}
