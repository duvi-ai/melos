import { ChevronLeft } from 'lucide-react';

import { IconLink } from '@/shared/ui/action/IconLink';

export function BackToLaunches() {
  return (
    <IconLink href="/launches" label="Back to launches">
      <ChevronLeft aria-hidden="true" />
    </IconLink>
  );
}
