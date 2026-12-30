import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default function LaunchesPage() {
  return (
    <>
      <SiteHeader title="Launches" />
      <PageBody>
        <EmptyState
          title="Launches are not built yet"
          description="Coordinated announcements appear here once the launches task is built."
        />
      </PageBody>
    </>
  );
}
