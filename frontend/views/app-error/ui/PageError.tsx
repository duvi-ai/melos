'use client';

import { useReportError } from '@/shared/lib/report-error';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export function PageError({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  useReportError(error);

  return (
    <>
      <SiteHeader title="Something went wrong" />
      <PageBody>
        <EmptyState
          title="Unable to show this page"
          description={
            error.digest
              ? `Trying again usually clears it. Reference ${error.digest}`
              : 'Trying again usually clears it.'
          }
          action={<PanelButton onClick={retry}>Try again</PanelButton>}
        />
      </PageBody>
    </>
  );
}
