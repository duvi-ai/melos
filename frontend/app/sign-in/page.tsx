import { safeNext } from '@/shared/lib/safe-next';
import { SignInView } from '@/views/sign-in';

export const dynamic = 'force-dynamic';

export default async function SignInPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string | string[] }>;
}) {
  const params = await searchParams;
  const raw = Array.isArray(params.next) ? params.next[0] : params.next;
  return <SignInView nextPath={safeNext(raw)} />;
}
