import { redirect } from 'next/navigation';

import { readCurrent } from '@/entities/session/server';
import { safeNext } from '@/shared/lib/safe-next';
import { SignInView } from '@/views/sign-in';

export const dynamic = 'force-dynamic';

export default async function SignInPage({
  searchParams,
}: PageProps<'/sign-in'>) {
  const next = safeNext((await searchParams).next);
  if (await readCurrent()) redirect(next ?? '/write');
  return <SignInView nextPath={next} />;
}
