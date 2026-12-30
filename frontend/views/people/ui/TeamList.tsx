'use client';

import { useState } from 'react';

import type { Team } from '@/entities/team';
import { apiFetch } from '@/shared/api/browser';
import { counted } from '@/shared/lib/format';
import { RowMenu } from '@/shared/ui/action/RowMenu';
import { Row, RowList } from '@/shared/ui/data/Row';
import { SettingAdd, SettingsCard } from '@/shared/ui/layout/SettingsSection';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { TeamDialog } from './TeamDialog';

export function TeamList({
  organizationId,
  teams,
  manages,
}: {
  organizationId: string;
  teams: Team[];
  manages: boolean;
}) {
  const [adding, setAdding] = useState(false);

  return (
    <>
      <SettingsCard>
        {teams.length > 0 ? (
          <RowList>
            {teams.map((team) => (
              <Row
                key={team.id}
                name={team.name}
                detail={counted(team.member_count, 'person', 'people')}
              >
                {manages && (
                  <RowMenu
                    label={`Options for ${team.name}`}
                    items={[
                      {
                        label: 'Remove team',
                        title: `Remove ${team.name}?`,
                        description:
                          'Its people stay in the organization without a team.',
                        confirmLabel: 'Remove team',
                        failure: 'Unable to remove this team. Try again.',
                        action: () =>
                          apiFetch(
                            `/organizations/${organizationId}/teams/${team.id}`,
                            { method: 'DELETE' },
                          ),
                      },
                    ]}
                  />
                )}
              </Row>
            ))}
          </RowList>
        ) : (
          <EmptyState
            compact
            title="No teams yet"
            description="Teams group people, so a long list is easier to read."
          />
        )}
        {manages && (
          <SettingAdd onClick={() => setAdding(true)}>Add a team</SettingAdd>
        )}
      </SettingsCard>
      <OverlayPresence>
        {adding && (
          <TeamDialog
            organizationId={organizationId}
            onClose={() => setAdding(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
