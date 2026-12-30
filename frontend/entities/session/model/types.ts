export type Role = 'member' | 'lead' | 'admin' | 'owner';

export type MyOrganization = {
  id: string;
  name: string;
  time_zone: string;
  role: Role;
  job_title: string;
};

export type Me = {
  id: string;
  email: string;
  name: string;
  time_zone: string;
  organizations: MyOrganization[];
};

export type SessionUser = {
  id: string;
  email: string;
  name: string;
  time_zone: string;
};

export type SessionData = {
  token: string;
  expires_at: string;
  user: SessionUser;
};

export type Organization = {
  id: string;
  name: string;
  time_zone: string;
  writing_rules: string;
  private_words: string[];
  role: Role;
  created_at: string;
};

export type Member = {
  user_id: string;
  email: string;
  name: string;
  role: Role;
  team_id: string | null;
  job_title: string;
  created_at: string;
};

export type MemberPage = {
  members: Member[];
  has_more: boolean;
  next_offset_id: string | null;
};

export type Team = {
  id: string;
  name: string;
  created_at: string;
};

export type TeamList = {
  teams: Team[];
};

export type Invite = {
  id: string;
  email: string;
  role: Role;
  team_id: string | null;
  expires_at: string | null;
  created_at: string;
};

export type InviteList = {
  invites: Invite[];
};

export type InviteLook = {
  organization_name: string;
  invited_by_name: string | null;
  email: string;
  role: Role;
};

export type InviteAccept = {
  token: string;
  expires_at: string;
  user: SessionUser;
  organization: MyOrganization;
};

export function isAdminRole(role: Role): boolean {
  return role === 'admin' || role === 'owner';
}
