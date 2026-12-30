import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default function UpdatesPage() {
  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody>
        <EmptyState
          title="Updates are not built yet"
          description="Finished work sent by coding agents appears here once the updates tasks are built."
        />
      </PageBody>
    </>
  );
}
