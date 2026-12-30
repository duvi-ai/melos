import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export default function ConnectionsPage() {
  return (
    <>
      <SiteHeader title="Connections" />
      <PageBody>
        <EmptyState
          title="Connections aren't here yet"
          description="Your coding agents will be on this page."
        />
      </PageBody>
    </>
  );
}
