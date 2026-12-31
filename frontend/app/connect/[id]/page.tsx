import { redirect } from 'next/navigation';

import { toResult } from '@/shared/api/to-result';
import { fetchAsPerson } from '@/shared/session';
import { ConnectView, type AgentRequest } from '@/views/connect';

export const instant = false;

export default async function ConnectPage({
  params,
}: PageProps<'/connect/[id]'>) {
  const { id } = await params;
  const path = `/connect/${encodeURIComponent(id)}`;
  const request = await toResult(
    () => fetchAsPerson<AgentRequest>(path),
    'Unable to open this request. Try again.',
  );
  if (!request.ok && request.code === 'UNAUTHORIZED')
    redirect(`/sign-in?next=${encodeURIComponent(path)}`);

  return <ConnectView path={path} request={request} />;
}
