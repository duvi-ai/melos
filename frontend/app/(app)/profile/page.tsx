import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default function ProfilePage() {
  return (
    <>
      <SiteHeader title="Profile" />
      <PageBody>
        <EmptyState
          title="Profile is not built yet"
          description="Your voice samples, notes, and posting days appear here once the profile task is built."
        />
      </PageBody>
    </>
  );
}
