import { LinkButton } from '@/shared/ui/action/LinkButton';
import { AuthShell, StatusActions, StatusCode } from '@/widgets/auth-shell';

export function NotFoundPage() {
  return (
    <AuthShell
      badge={<StatusCode code="404" />}
      title="This page does not exist"
      lede="The link may be out of date, or the page has moved."
    >
      <StatusActions>
        <LinkButton href="/" variant="primary">
          Back to Melos
        </LinkButton>
      </StatusActions>
    </AuthShell>
  );
}
