'use client';

import { reloadIfUpdated } from '@/shared/api/reload-if-updated';
import { signOut as signOutOnServer } from '../server';

export async function signOut(): Promise<void> {
  try {
    await signOutOnServer();
  } catch (error) {
    reloadIfUpdated(error);
    throw error;
  }
}
