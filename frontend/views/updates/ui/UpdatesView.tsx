'use client';

import type { Feature } from '@/entities/feature';
import type { MemberPage } from '@/entities/member';
import {
  isFiltered,
  updatesPath,
  type Update,
  type UpdateFilters,
  type UpdatePage,
} from '@/entities/update';
import { SettingsLayout } from '@/shared/ui/layout/SettingsSection';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { UpdateFeed } from './UpdateFeed';
import { UpdateFilterBar } from './UpdateFilterBar';
import styles from './updates.module.css';

const FEW_UPDATES = 12;

export function UpdatesView({
  organizationId,
  personId,
  mcpUrl,
  filters,
  first,
  features,
  members,
  opened,
}: {
  organizationId: string;
  personId: string;
  mcpUrl: string;
  filters: UpdateFilters;
  first: UpdatePage;
  features: Feature[];
  members: MemberPage;
  opened: Update | null;
}) {
  const many = first.has_more || first.updates.length > FEW_UPDATES;

  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <div className={styles.page}>
            {(many || isFiltered(filters)) && (
              <UpdateFilterBar
                personId={personId}
                filters={filters}
                features={features}
                members={members}
              />
            )}
            <UpdateFeed
              key={updatesPath(organizationId, filters)}
              organizationId={organizationId}
              personId={personId}
              mcpUrl={mcpUrl}
              filters={filters}
              first={first}
              opened={opened}
            />
          </div>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
