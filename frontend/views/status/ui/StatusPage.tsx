import { connection } from 'next/server';

import { callBackend } from '@/shared/api/upstream';
import { AuthShell, StatusBadge } from '@/widgets/auth-shell';

async function isBackendReady(): Promise<boolean> {
  try {
    return (await callBackend('/ready')).ok;
  } catch {
    return false;
  }
}

export async function StatusPage() {
  await connection();
  const ready = await isBackendReady();

  return ready ? (
    <AuthShell
      badge={<StatusBadge tone="ok" />}
      title="Melos is running"
      lede="The website, the API and the database can reach each other."
    />
  ) : (
    <AuthShell
      badge={<StatusBadge tone="danger" />}
      title="The API is not answering"
      lede="The website works, but it cannot reach the API. Check the backend's log."
    />
  );
}
