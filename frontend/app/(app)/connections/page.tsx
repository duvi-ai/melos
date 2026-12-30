import { readConnections } from '@/entities/connection/server';
import { readCurrent } from '@/entities/session/server';
import { publicUrl } from '@/shared/config/env';
import { ConnectionsView } from '@/views/connections';

export default async function ConnectionsPage() {
  const current = await readCurrent();
  if (!current?.organization) return null;

  const { organization } = current;
  const list = await readConnections(organization.id);
  const mcpUrl = `${publicUrl()}/mcp`;

  return (
    <ConnectionsView
      key={organization.id}
      organizationId={organization.id}
      mcpUrl={mcpUrl}
      connections={list.connections}
    />
  );
}
