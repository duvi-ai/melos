import { NextResponse, type NextRequest } from 'next/server';

import { callBackend } from '@/shared/api/upstream';
import { readSession } from '@/shared/session';

const PASSED_HEADERS = [
  'content-type',
  'content-length',
  'content-disposition',
  'cache-control',
  'content-range',
  'accept-ranges',
  'x-accel-buffering',
  'x-content-type-options',
];
const FORWARDED_HEADERS = ['content-type', 'accept', 'last-event-id', 'range'];

const READS = ['GET', 'HEAD'];

function refuse(status: number, code: string, message: string) {
  return NextResponse.json(
    { error: { code, message, rid: crypto.randomUUID() } },
    { status },
  );
}

function fromAnotherSite(request: NextRequest): boolean {
  const site = request.headers.get('sec-fetch-site');
  return site !== null && site !== 'same-origin';
}

async function forward(
  request: NextRequest,
  path: string[],
): Promise<Response> {
  const hasBody = !READS.includes(request.method);
  if (hasBody && fromAnotherSite(request)) {
    return refuse(403, 'FORBIDDEN', 'This came from another site');
  }
  const session = await readSession();
  if (!session) return refuse(401, 'UNAUTHORIZED', 'Sign in again');
  const headers = new Headers();
  for (const name of FORWARDED_HEADERS) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const upstream = await callBackend(
    `/${path.map(encodeURIComponent).join('/')}${request.nextUrl.search}`,
    {
      method: request.method,
      headers,
      token: session.token,
      signal: request.signal,
      body: hasBody ? request.body : undefined,
      ...(hasBody ? { duplex: 'half' } : {}),
    } as RequestInit & { token: string },
  );
  const out = new Headers();
  for (const name of PASSED_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) out.set(name, value);
  }
  return new Response(upstream.body, { status: upstream.status, headers: out });
}

type Context = { params: Promise<{ path: string[] }> };

async function handle(request: NextRequest, context: Context) {
  return forward(request, (await context.params).path);
}

export {
  handle as GET,
  handle as POST,
  handle as PATCH,
  handle as PUT,
  handle as DELETE,
};
