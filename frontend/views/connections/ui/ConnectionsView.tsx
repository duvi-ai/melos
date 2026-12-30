'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';

import type { Connection } from '@/entities/connection';
import { ConnectDialog } from '@/features/agent-connect';
import { RowList } from '@/shared/ui/data/Row';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import {
  SettingAdd,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { ConnectionRow } from './ConnectionRow';

export function ConnectionsView({
  organizationId,
  mcpUrl,
  connections,
}: {
  organizationId: string;
  mcpUrl: string;
  connections: Connection[];
}) {
  const router = useRouter();
  const [connecting, setConnecting] = useState(false);

  function close() {
    setConnecting(false);
    router.refresh();
  }

  return (
    <>
      <SiteHeader title="Connections" />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <SettingsGroup
            heading="Your coding agents"
            description="They tell Melos what you finished."
          >
            <SettingsCard>
              {connections.length > 0 ? (
                <RowList>
                  {connections.map((connection) => (
                    <ConnectionRow
                      key={connection.id}
                      organizationId={organizationId}
                      connection={connection}
                    />
                  ))}
                </RowList>
              ) : (
                <EmptyState
                  compact
                  title="No coding agent yet"
                  description="Connect one, and its finished work shows up in Updates."
                />
              )}
              <SettingAdd onClick={() => setConnecting(true)}>
                Connect a coding agent
              </SettingAdd>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
      <OverlayPresence>
        {connecting && (
          <ConnectDialog
            organizationId={organizationId}
            mcpUrl={mcpUrl}
            onClose={close}
          />
        )}
      </OverlayPresence>
    </>
  );
}
