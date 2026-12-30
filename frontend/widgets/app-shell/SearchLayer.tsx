'use client';

import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { useSearch } from './search-context';
import { SearchDialog } from './SearchDialog';

export function SearchLayer({
  organizationId,
  personId,
}: {
  organizationId: string;
  personId: string;
}) {
  const { open, closeSearch } = useSearch();

  return (
    <OverlayPresence>
      {open && (
        <SearchDialog
          organizationId={organizationId}
          personId={personId}
          onClose={closeSearch}
        />
      )}
    </OverlayPresence>
  );
}
