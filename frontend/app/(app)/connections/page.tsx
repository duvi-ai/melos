import { readConnections } from '@/entities/connection/server';
import { readCurrent } from '@/entities/session/server';
import { mcpUrl } from '@/shared/config/env';
import { ConnectionsView } from '@/views/connections';

export default async function ConnectionsPage() {
  const current = await readCurrent();
  if (!current?.organization) return null;

  const { id } = current.organization;
  return (
    <ConnectionsView
      key={id}
      organizationId={id}
      mcpUrl={mcpUrl()}
      connections={await readConnections(id)}
    />
  );
}
