import 'server-only';

import { cookies } from 'next/headers';

import { publicUrl } from '@/shared/config/env';
import { seal, unseal } from './seal';
import { SESSION_COOKIE, type Session } from './session-types';

export function cookieOptions() {
  return {
    httpOnly: true,
    secure: publicUrl().startsWith('https://'),
    sameSite: 'lax',
    path: '/',
  } as const;
}

export async function readSession(): Promise<Session | null> {
  const sealed = (await cookies()).get(SESSION_COOKIE)?.value;
  return sealed ? unseal(sealed) : null;
}

export async function writeSession(session: Session): Promise<void> {
  (await cookies()).set(SESSION_COOKIE, await seal(session), {
    ...cookieOptions(),
    expires: new Date(session.expiresAt),
  });
}

export async function clearSession(): Promise<void> {
  (await cookies()).delete(SESSION_COOKIE);
}
