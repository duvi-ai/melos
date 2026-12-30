import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default function ConnectionsPage() {
  return (
    <>
      <SiteHeader title="Connections" />
      <PageBody>
        <EmptyState
          title="Connections are not built yet"
          description="Your coding agents appear here once the MCP tasks are built."
        />
      </PageBody>
    </>
  );
}
