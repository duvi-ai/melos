import { handleTunnelRequest } from '@sentry/nextjs';

export async function POST({ url, headers, body }: Request) {
  return handleTunnelRequest(
    new Request(url, {
      method: 'POST',
      headers: { 'content-length': headers.get('content-length') ?? '0' },
      body,
      duplex: 'half',
    } as RequestInit),
  );
}
