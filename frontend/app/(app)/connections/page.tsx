import { readConnections } from '@/entities/connection/server';
import {
  pickCurrentOrg,
  readCurrentOrgId,
  readMe,
} from '@/entities/session/server';
import { publicUrl } from '@/shared/config/env';
import { ConnectionsView } from '@/views/connections';

export const dynamic = 'force-dynamic';

export default async function ConnectionsPage() {
  const [me, preferredOrgId] = await Promise.all([
    readMe(),
    readCurrentOrgId(),
  ]);
  const currentOrg = me
    ? pickCurrentOrg(me.organizations, preferredOrgId)
    : null;
  if (!me || !currentOrg) return null;

  const list = await readConnections(currentOrg.id);
  const mcpUrl = `${publicUrl()}/mcp`;

  return (
    <ConnectionsView
      organizationId={currentOrg.id}
      mcpUrl={mcpUrl}
      connections={list.connections}
    />
  );
}
