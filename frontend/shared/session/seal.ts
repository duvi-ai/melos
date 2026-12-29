import 'server-only';

import { EncryptJWT, jwtDecrypt } from 'jose';

import { secretKey } from '@/shared/config/env';
import type { Session } from './session-types';

let cachedKey: Uint8Array | null = null;

async function key(): Promise<Uint8Array> {
  if (!cachedKey) {
    const digest = await crypto.subtle.digest(
      'SHA-256',
      new TextEncoder().encode(`melos-frontend:${secretKey()}`),
    );
    cachedKey = new Uint8Array(digest);
  }
  return cachedKey;
}

export async function seal(session: Session): Promise<string> {
  return new EncryptJWT({ ...session })
    .setProtectedHeader({ alg: 'dir', enc: 'A256GCM' })
    .setIssuedAt()
    .setExpirationTime(Math.floor(session.expiresAt / 1000))
    .encrypt(await key());
}

export async function unseal(sealed: string): Promise<Session | null> {
  try {
    const { payload } = await jwtDecrypt(sealed, await key());
    const { token, userId, expiresAt } = payload as Partial<Session>;
    if (
      typeof token !== 'string' ||
      typeof userId !== 'string' ||
      typeof expiresAt !== 'number'
    ) {
      return null;
    }
    return { token, userId, expiresAt };
  } catch {
    return null;
  }
}
