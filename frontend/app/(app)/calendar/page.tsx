import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export default function CalendarPage() {
  return (
    <>
      <SiteHeader title="Calendar" />
      <PageBody>
        <EmptyState
          title="The calendar isn't here yet"
          description="Everyone's planned and posted posts will be on this page."
        />
      </PageBody>
    </>
  );
}
