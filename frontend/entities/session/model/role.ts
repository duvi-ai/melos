export type Role = 'member' | 'lead' | 'admin' | 'owner';

export const ROLE_LABELS: Record<Role, string> = {
  member: 'Member',
  lead: 'Team lead',
  admin: 'Admin',
  owner: 'Owner',
};

export const ROLE_DESCRIPTIONS: Record<Role, string> = {
  member: 'Writes their own posts and comments on others.',
  lead: 'Writes their own posts and adds launches.',
  admin:
    'Adds launches, invites and removes people, and changes teams and settings.',
  owner: 'Everything, including other owners and deleting the organization.',
};

export function isAdminRole(role: Role): boolean {
  return role === 'admin' || role === 'owner';
}

export function runsLaunches(role: Role): boolean {
  return role !== 'member';
}

export function rolesGivenBy(role: Role): Role[] {
  if (role === 'owner') return ['member', 'lead', 'admin', 'owner'];
  return role === 'admin' ? ['member', 'lead'] : [];
}
