import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export default function LaunchesPage() {
  return (
    <>
      <SiteHeader title="Launches" />
      <PageBody>
        <EmptyState
          title="Launches aren't here yet"
          description="Posts that go out together will be on this page."
        />
      </PageBody>
    </>
  );
}
