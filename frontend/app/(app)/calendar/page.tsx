import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export const dynamic = 'force-dynamic';

export default function CalendarPage() {
  return (
    <>
      <SiteHeader title="Calendar" />
      <PageBody>
        <EmptyState
          title="Calendar is not built yet"
          description="Everyone's planned and posted posts appear here once the calendar task is built."
        />
      </PageBody>
    </>
  );
}
