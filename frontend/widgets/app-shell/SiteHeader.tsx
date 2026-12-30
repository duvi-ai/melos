import type { ReactNode } from 'react';
import { WorkspaceHeader } from '@/shared/ui/layout/WorkspaceHeader';
import { Bell } from './Bell';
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
      actions={
        <>
          {actions}
          <Bell place="header" />
        </>
      }
      leading={
        <>
          <SidebarTrigger />
          {back}
        </>
      }
    />
  );
}
