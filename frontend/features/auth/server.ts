'use server';

import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

import type { InviteAccept, InviteLook } from '@/entities/invite';
import type { SessionData } from '@/entities/session';
import {
  clearCurrentOrganization,
  writeCurrentOrganization,
} from '@/entities/session/server';
import { toResult, type ActionResult } from '@/shared/api/action';
import { fetchBackend } from '@/shared/api/upstream';
import { publicUrl } from '@/shared/config/env';
import { safeNext } from '@/shared/lib/safe-next';
import { clearSession, fetchAsPerson, writeSession } from '@/shared/session';

const NEXT_COOKIE = 'melos_next';
const NEXT_MAX_AGE = 60 * 15;
const HOME = '/write';

function post<T>(path: string, body: Record<string, string>): Promise<T> {
  return fetchBackend<T>(path, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
}

async function startSession(data: SessionData): Promise<void> {
  await writeSession({
    token: data.token,
    userId: data.user.id,
    expiresAt: Date.parse(data.expires_at),
  });
}

async function endSession(): Promise<void> {
  await clearSession();
  await clearCurrentOrganization();
}

export async function requestSignInLink(
  email: string,
  nextPath: string | null,
): Promise<ActionResult<void>> {
  return toResult(async () => {
    await post('/auth/links', { email });
    const jar = await cookies();
    const next = safeNext(nextPath);
    if (!next) {
      jar.delete(NEXT_COOKIE);
      return;
    }
    jar.set(NEXT_COOKIE, next, {
      httpOnly: true,
      secure: publicUrl().startsWith('https://'),
      sameSite: 'lax',
      path: '/',
      maxAge: NEXT_MAX_AGE,
    });
  }, 'Unable to send a sign-in link. Try again.');
}

export async function completeSignIn(
  token: string,
): Promise<ActionResult<string>> {
  return toResult(async () => {
    await startSession(await post<SessionData>('/auth/sessions', { token }));
    const jar = await cookies();
    const next = safeNext(jar.get(NEXT_COOKIE)?.value ?? null);
    jar.delete(NEXT_COOKIE);
    return next ?? HOME;
  }, 'Unable to sign in. Try again.');
}

export async function lookUpInvite(
  token: string,
): Promise<ActionResult<InviteLook>> {
  return toResult(
    () => post<InviteLook>('/invites/look', { token }),
    'Unable to open this invite. Try again.',
  );
}

export async function acceptInvite(
  token: string,
): Promise<ActionResult<string>> {
  return toResult(async () => {
    const accepted = await post<InviteAccept>('/invites/accept', { token });
    await startSession(accepted);
    await writeCurrentOrganization(accepted.organization.id);
    return HOME;
  }, 'Unable to accept this invite. Try again.');
}

export async function chooseOrganization(id: string): Promise<void> {
  await writeCurrentOrganization(id);
}

export async function signOut(): Promise<void> {
  await fetchAsPerson('/auth/sessions/current', { method: 'DELETE' }).catch(
    () => undefined,
  );
  await endSession();
  redirect('/sign-in');
}

export async function clearEndedSession(nextPath: string): Promise<void> {
  await endSession();
  const next = safeNext(nextPath);
  redirect(next ? `/sign-in?next=${encodeURIComponent(next)}` : '/sign-in');
}
