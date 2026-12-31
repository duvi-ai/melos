import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { BackToLaunches } from './BackToLaunches';

export function LaunchGone() {
  return (
    <>
      <SiteHeader title="Launch" back={<BackToLaunches />} />
      <PageBody>
        <EmptyState
          title="This launch isn’t here"
          description="Somebody may have deleted it."
        />
      </PageBody>
    </>
  );
}
