'use client';

import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { TimeZoneRow } from '@/shared/ui/form/TimeZoneRow';

export function OrganizationTimeZone({
  organization,
  timeZones,
  editable,
}: {
  organization: Organization;
  timeZones: string[];
  editable: boolean;
}) {
  return (
    <TimeZoneRow
      description="Decides when a day starts and ends"
      value={organization.time_zone}
      timeZones={timeZones}
      editable={editable}
      save={(timeZone) =>
        apiFetch(`/organizations/${organization.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ time_zone: timeZone }),
        })
      }
    />
  );
}
