import { headers } from 'next/headers';
import { redirect } from 'next/navigation';

import { isErrorEnvelope, isSuccessEnvelope } from '@/shared/api/envelope';
import { callBackend } from '@/shared/api/upstream';
import { safeNext } from '@/shared/lib/safe-next';
import { readSession } from '@/shared/session';
import { ConnectView, type ConnectRequestData } from '@/views/connect';

export const dynamic = 'force-dynamic';

export default async function ConnectPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const session = await readSession();
  const requestHeaders = await headers();
  const nextPath =
    safeNext(requestHeaders.get('x-melos-path')) ??
    `/connect/${encodeURIComponent(id)}`;

  if (!session) {
    redirect(`/sign-in?next=${encodeURIComponent(nextPath)}`);
  }

  const response = await callBackend(`/connect/${encodeURIComponent(id)}`, {
    token: session.token,
  });

  if (response.status === 401) {
    redirect(`/sign-in?next=${encodeURIComponent(nextPath)}`);
  }

  const body: unknown = await response.json().catch(() => null);
  if (!response.ok || !isSuccessEnvelope<ConnectRequestData>(body)) {
    const message = isErrorEnvelope(body)
      ? body.error.message
      : 'This connection request expired or was already used.';
    return <ConnectView requestId={id} initialError={message} />;
  }

  return <ConnectView requestId={id} initial={body.data} />;
}
