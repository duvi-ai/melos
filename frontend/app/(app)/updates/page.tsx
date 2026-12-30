import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export default function UpdatesPage() {
  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody>
        <EmptyState
          title="Updates aren't here yet"
          description="Finished work from coding agents will be on this page."
        />
      </PageBody>
    </>
  );
}
