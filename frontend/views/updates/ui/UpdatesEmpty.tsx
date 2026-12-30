'use client';

import { useState } from 'react';

import { ConnectDialog } from '@/features/agent-connect';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';

export function UpdatesEmpty({
  organizationId,
  mcpUrl,
  filtered,
}: {
  organizationId: string;
  mcpUrl: string;
  filtered: boolean;
}) {
  const [connecting, setConnecting] = useState(false);

  if (filtered)
    return (
      <EmptyState
        title="Nothing matches"
        description="Try fewer words, or other filters."
        action={<PanelButton href="/updates">Show all updates</PanelButton>}
      />
    );

  return (
    <>
      <EmptyState
        title="No updates yet"
        description="Finished work shows up here when a coding agent sends it."
        action={
          <PanelButton variant="primary" onClick={() => setConnecting(true)}>
            Connect a coding agent
          </PanelButton>
        }
      />
      <OverlayPresence>
        {connecting && (
          <ConnectDialog
            organizationId={organizationId}
            mcpUrl={mcpUrl}
            onClose={() => setConnecting(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
