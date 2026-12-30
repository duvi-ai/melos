import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default function WritePage() {
  return (
    <>
      <SiteHeader title="Write" />
      <PageBody>
        <EmptyState
          title="Posts are not built yet"
          description="Your drafts and editor appear here once the posts tasks are built."
        />
      </PageBody>
    </>
  );
}
