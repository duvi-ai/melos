import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export default function WritePage() {
  return (
    <>
      <SiteHeader title="Write" />
      <PageBody>
        <EmptyState
          title="Posts aren't here yet"
          description="Your drafts and the editor will be on this page."
        />
      </PageBody>
    </>
  );
}
