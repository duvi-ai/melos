import type {
  MyOrganization,
  Role,
  SessionData,
} from '@/entities/session/@x/invite';
import type { CursorPage } from '@/shared/api/cursor';

export type Invite = {
  id: string;
  email: string;
  role: Role;
  team_id: string | null;
  expires_at: string | null;
  created_at: string;
};

export type InvitePage = CursorPage & { invites: Invite[] };

export type InviteLook = {
  organization_name: string;
  invited_by_name: string | null;
  email: string;
  role: Role;
};

export type InviteAccept = SessionData & { organization: MyOrganization };
