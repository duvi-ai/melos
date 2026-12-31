import { NextResponse, type NextRequest } from 'next/server';

import { readSession } from '@/shared/session';

export async function proxy(request: NextRequest) {
  if (await readSession()) return NextResponse.next();

  const { pathname, search } = request.nextUrl;
  const signIn = new URL('/sign-in', request.url);
  signIn.searchParams.set('next', `${pathname}${search}`);
  return NextResponse.redirect(signIn);
}

export const config = {
  matcher: [
    '/connect/:path*',
    '/write/:path*',
    '/calendar/:path*',
    '/launches/:path*',
    '/updates/:path*',
    '/profile/:path*',
    '/people/:path*',
    '/connections/:path*',
    '/settings/:path*',
  ],
};
