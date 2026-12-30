import type { ReactNode } from 'react';
import { WorkspaceHeader } from '@/shared/ui/layout/WorkspaceHeader';
import { SidebarTrigger } from './SidebarTrigger';

export function SiteHeader({
  title,
  back,
  actions,
}: {
  title: ReactNode;
  back?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <WorkspaceHeader
      title={title}
      actions={actions}
      leading={
        <>
          <SidebarTrigger />
          {back}
        </>
      }
    />
  );
}
