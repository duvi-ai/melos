'use client';

import { useReportError } from '@/shared/lib/report-error';
import { Button } from '@/shared/ui/action/Button';
import {
  AuthShell,
  StatusActions,
  StatusCode,
  StatusNote,
} from '@/widgets/auth-shell';

export function AppErrorPage({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  useReportError(error);

  return (
    <AuthShell
      badge={<StatusCode code="Error" />}
      title="Unable to show this page"
      lede="Trying again usually clears it."
    >
      <StatusActions>
        <Button variant="primary" size="large" block onClick={retry}>
          Try again
        </Button>
        {error.digest && <StatusNote>Reference {error.digest}</StatusNote>}
      </StatusActions>
    </AuthShell>
  );
}
