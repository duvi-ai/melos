'use client';

import { Mail, Plus, Trash2, Users } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';

import {
  isAdminRole,
  type Invite,
  type Member,
  type MemberPage,
  type Role,
  type Team,
} from '@/entities/session';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { cursorQuery } from '@/shared/api/cursor';
import { nameInitials } from '@/shared/lib/initials';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { useWrite } from '@/shared/lib/use-write';
import { Button } from '@/shared/ui/action/Button';
import { IconButton } from '@/shared/ui/action/IconButton';
import { DateTime } from '@/shared/ui/data/DateTime';
import { ListMore } from '@/shared/ui/data/ListMore';
import { SearchField } from '@/shared/ui/data/SearchField';
import { Field } from '@/shared/ui/field/Field';
import { Input } from '@/shared/ui/field/Input';
import { Select } from '@/shared/ui/field/Select';
import { FormError } from '@/shared/ui/form/FormError';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
} from '@/shared/ui/layout/SettingsSection';
import { ConfirmDialog } from '@/shared/ui/overlay/ConfirmDialog';
import { Modal } from '@/shared/ui/overlay/Modal';
import { Badge } from '@/shared/ui/status/Badge';
import { Count } from '@/shared/ui/status/Count';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './PeopleView.module.css';

const SEARCH_THRESHOLD = 12;

type TabEntry = {
  key: 'members' | 'invites' | 'teams';
  label: string;
  href: string;
  count?: number;
};

function countLabel(count: number, singular: string, plural: string): string {
  return `${count} ${count === 1 ? singular : plural}`;
}

export function PeopleView({
  organizationId,
  currentUserId,
  currentRole,
  activeTab,
  firstMembers,
  teams,
  invites,
  searchQuery,
}: {
  organizationId: string;
  currentUserId: string;
  currentRole: Role;
  activeTab: 'members' | 'invites' | 'teams';
  firstMembers: MemberPage;
  teams: Team[];
  invites: Invite[];
  searchQuery: string;
}) {
  const router = useRouter();
  const canManage = isAdminRole(currentRole);
  const isOwner = currentRole === 'owner';
  const showTeamsTab = canManage || teams.length > 0;

  useSignal('member', () => {
    router.refresh();
  });

  const page = useCursorPage<Member, MemberPage>({
    first: firstMembers,
    select: (data) => data.members,
    identify: (member) => member.user_id,
    path: (cursor) =>
      `/organizations/${encodeURIComponent(organizationId)}/members${cursorQuery(
        {
          limit: 25,
          cursor,
          params: { query: searchQuery || undefined },
        },
      )}`,
    fallbackError: 'Unable to load more people. Try again.',
  });

  const inviteWrite = useWrite();
  const teamWrite = useWrite();
  const memberWrite = useWrite();

  const [inviteOpen, setInviteOpen] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<Role>('member');
  const [inviteTeamId, setInviteTeamId] = useState('');
  const [teamOpen, setTeamOpen] = useState(false);
  const [teamName, setTeamName] = useState('');
  const [removeTarget, setRemoveTarget] = useState<Member | null>(null);
  const [rowErrorUserId, setRowErrorUserId] = useState<string | null>(null);

  const teamNameById = new Map(teams.map((team) => [team.id, team.name]));

  const tabs: TabEntry[] = [
    { key: 'members', label: 'Everyone', href: '/people' },
  ];
  if (canManage) {
    tabs.push({
      key: 'invites',
      label: 'Invites',
      href: '/people?tab=invites',
      count: invites.length > 0 ? invites.length : undefined,
    });
  }
  if (showTeamsTab) {
    tabs.push({
      key: 'teams',
      label: 'Teams',
      href: '/people?tab=teams',
      count: teams.length > 0 ? teams.length : undefined,
    });
  }

  const showSearch =
    page.items.length > SEARCH_THRESHOLD ||
    firstMembers.has_more ||
    Boolean(searchQuery);

  function canEditRole(target: Member): boolean {
    if (!canManage || target.user_id === currentUserId) return false;
    if (isOwner) return true;
    return target.role === 'member' || target.role === 'lead';
  }

  function canEditTeam(target: Member): boolean {
    if (!canManage || teams.length === 0) return false;
    if (target.user_id === currentUserId || isOwner) return true;
    return target.role === 'member' || target.role === 'lead';
  }

  function memberMeta(member: Member): string {
    const parts: string[] = [];
    if (member.job_title) parts.push(member.job_title);
    const teamLabel = member.team_id ? teamNameById.get(member.team_id) : null;
    if (teamLabel && !canEditTeam(member)) parts.push(teamLabel);
    parts.push(member.email);
    return parts.join(' · ');
  }

  function roleOptions(): Role[] {
    return isOwner ? ['member', 'lead', 'admin', 'owner'] : ['member', 'lead'];
  }

  async function onInvite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await inviteWrite.run(
      () =>
        apiFetch(
          `/organizations/${encodeURIComponent(organizationId)}/invites`,
          {
            method: 'POST',
            body: JSON.stringify({
              email: inviteEmail,
              role: inviteRole,
              team_id: inviteTeamId || null,
            }),
          },
        ),
      'Unable to send invite. Try again.',
      {
        ALREADY_MEMBER: 'That person is already in this organization.',
        FORBIDDEN: 'Your role cannot invite that role.',
      },
    );
    if (result.ok) {
      setInviteEmail('');
      setInviteRole('member');
      setInviteTeamId('');
      setInviteOpen(false);
      router.refresh();
    }
  }

  async function onCancelInvite(inviteId: string) {
    const result = await inviteWrite.run(
      () =>
        apiFetch(
          `/organizations/${encodeURIComponent(organizationId)}/invites/${encodeURIComponent(inviteId)}`,
          { method: 'DELETE' },
        ),
      'Unable to cancel invite. Try again.',
    );
    if (result.ok) router.refresh();
  }

  async function onCreateTeam(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await teamWrite.run(
      () =>
        apiFetch(`/organizations/${encodeURIComponent(organizationId)}/teams`, {
          method: 'POST',
          body: JSON.stringify({ name: teamName }),
        }),
      'Unable to create team. Try again.',
    );
    if (result.ok) {
      setTeamName('');
      setTeamOpen(false);
      router.refresh();
    }
  }

  async function onDeleteTeam(teamId: string) {
    const result = await teamWrite.run(
      () =>
        apiFetch(
          `/organizations/${encodeURIComponent(organizationId)}/teams/${encodeURIComponent(teamId)}`,
          { method: 'DELETE' },
        ),
      'Unable to delete team. Try again.',
    );
    if (result.ok) router.refresh();
  }

  async function onRoleChange(target: Member, role: string) {
    setRowErrorUserId(target.user_id);
    const result = await memberWrite.run(
      () =>
        apiFetch<Member>(
          `/organizations/${encodeURIComponent(organizationId)}/members/${encodeURIComponent(target.user_id)}`,
          { method: 'PATCH', body: JSON.stringify({ role }) },
        ),
      'Unable to update role. Try again.',
      {
        FORBIDDEN: 'Your role cannot change this member.',
        LAST_OWNER: 'There must always be at least one owner.',
        OWN_ROLE: 'Nobody changes their own role.',
      },
    );
    if (!result.ok) return;
    setRowErrorUserId(null);
    page.update((items) =>
      items.map((item) =>
        item.user_id === target.user_id ? result.value : item,
      ),
    );
  }

  async function onTeamChange(target: Member, nextTeamId: string) {
    setRowErrorUserId(target.user_id);
    const result = await memberWrite.run(
      () =>
        apiFetch<Member>(
          `/organizations/${encodeURIComponent(organizationId)}/members/${encodeURIComponent(target.user_id)}`,
          {
            method: 'PATCH',
            body: JSON.stringify({ team_id: nextTeamId || null }),
          },
        ),
      'Unable to update team. Try again.',
      {
        FORBIDDEN: 'Your role cannot change this member.',
        TEAM_NOT_FOUND: 'That team no longer exists.',
      },
    );
    if (!result.ok) return;
    setRowErrorUserId(null);
    page.update((items) =>
      items.map((item) =>
        item.user_id === target.user_id ? result.value : item,
      ),
    );
  }

  async function onConfirmRemove() {
    if (!removeTarget) return;
    const target = removeTarget;
    const result = await memberWrite.run(
      () =>
        apiFetch(
          `/organizations/${encodeURIComponent(organizationId)}/members/${encodeURIComponent(target.user_id)}`,
          { method: 'DELETE' },
        ),
      'Unable to remove member. Try again.',
      {
        FORBIDDEN: 'Your role cannot remove this member.',
        LAST_OWNER: 'There must always be at least one owner.',
      },
    );
    if (result.ok) {
      page.update((items) =>
        items.filter((item) => item.user_id !== target.user_id),
      );
      setRemoveTarget(null);
    }
  }

  const memberSummary = page.cursor
    ? `${page.items.length}+ members`
    : countLabel(page.items.length, 'member', 'members');

  const headerUsage =
    activeTab === 'invites'
      ? `${invites.length} pending`
      : activeTab === 'teams'
        ? countLabel(teams.length, 'team', 'teams')
        : memberSummary;

  const heading =
    activeTab === 'invites'
      ? 'Invites'
      : activeTab === 'teams'
        ? 'Teams'
        : 'Members';

  return (
    <>
      <SiteHeader title="People" />
      <PageBody flush layout="settings">
        <div className={styles.page}>
          <SettingsGroup
            heading={heading}
            action={
              <span className={styles.headActions}>
                <span className={styles.usage}>{headerUsage}</span>
                {canManage && activeTab === 'teams' && (
                  <Button
                    variant="primary"
                    type="button"
                    onClick={() => {
                      teamWrite.touch();
                      setTeamOpen(true);
                    }}
                  >
                    <Plus size={15} aria-hidden="true" />
                    Add team
                  </Button>
                )}
                {canManage && activeTab !== 'teams' && (
                  <Button
                    variant="primary"
                    type="button"
                    onClick={() => {
                      inviteWrite.touch();
                      setInviteOpen(true);
                    }}
                  >
                    <Plus size={15} aria-hidden="true" />
                    Invite people
                  </Button>
                )}
              </span>
            }
          >
            {tabs.length >= 2 && (
              <nav className={styles.tabs} aria-label="People">
                {tabs.map((tab) => (
                  <Link
                    key={tab.key}
                    href={tab.href}
                    className={styles.tab}
                    aria-current={tab.key === activeTab ? 'page' : undefined}
                  >
                    {tab.label}
                    {tab.count !== undefined && <Count value={tab.count} />}
                  </Link>
                ))}
              </nav>
            )}

            {activeTab === 'members' && (
              <>
                {showSearch && (
                  <div className={styles.search}>
                    <SearchField label="Search name or email" />
                  </div>
                )}
                {page.items.length > 0 ? (
                  <SettingsCard>
                    {page.items.map((member) => (
                      <SettingRow
                        key={member.user_id}
                        label={
                          <span className={styles.person}>
                            <span className={styles.avatar} aria-hidden="true">
                              {nameInitials(member.name)}
                            </span>
                            <span className={styles.personText}>
                              <span className={styles.personLine}>
                                <span className={styles.personName}>
                                  {member.name}
                                </span>
                                {member.user_id === currentUserId && (
                                  <Badge tone="neutral">You</Badge>
                                )}
                              </span>
                              <span className={styles.personMeta}>
                                {memberMeta(member)}
                              </span>
                              {rowErrorUserId === member.user_id &&
                                memberWrite.error && (
                                  <span className={styles.inlineError}>
                                    {memberWrite.error}
                                  </span>
                                )}
                            </span>
                          </span>
                        }
                      >
                        <div className={styles.memberActions}>
                          {canEditTeam(member) && (
                            <div className={styles.teamSelect}>
                              <Select
                                aria-label={`Team for ${member.name}`}
                                value={member.team_id ?? ''}
                                disabled={memberWrite.pending}
                                onChange={(event) =>
                                  void onTeamChange(member, event.target.value)
                                }
                              >
                                <option value="">No team</option>
                                {teams.map((team) => (
                                  <option key={team.id} value={team.id}>
                                    {team.name}
                                  </option>
                                ))}
                              </Select>
                            </div>
                          )}
                          {canEditRole(member) ? (
                            <>
                              <div className={styles.roleSelect}>
                                <Select
                                  aria-label={`Role for ${member.name}`}
                                  value={member.role}
                                  disabled={memberWrite.pending}
                                  onChange={(event) =>
                                    void onRoleChange(
                                      member,
                                      event.target.value,
                                    )
                                  }
                                >
                                  {roleOptions().map((option) => (
                                    <option key={option} value={option}>
                                      {option}
                                    </option>
                                  ))}
                                </Select>
                              </div>
                              <IconButton
                                label={`Remove ${member.name}`}
                                onClick={() => setRemoveTarget(member)}
                              >
                                <Trash2 size={15} aria-hidden="true" />
                              </IconButton>
                            </>
                          ) : (
                            <Badge tone="neutral">{member.role}</Badge>
                          )}
                        </div>
                      </SettingRow>
                    ))}
                  </SettingsCard>
                ) : (
                  <EmptyState
                    compact
                    title="No members found"
                    description={
                      searchQuery
                        ? `No member matches "${searchQuery}".`
                        : 'Invite someone to join this organization.'
                    }
                  />
                )}
                <div className={styles.foot}>
                  <span role="status">{memberSummary}</span>
                  {page.cursor && (
                    <ListMore
                      more={Boolean(page.cursor)}
                      pending={page.pending}
                      error={page.error}
                      onMore={() => void page.loadMore()}
                    />
                  )}
                </div>
              </>
            )}

            {activeTab === 'invites' && canManage && (
              <>
                {invites.length > 0 ? (
                  <SettingsCard>
                    {invites.map((invite) => (
                      <SettingRow
                        key={invite.id}
                        label={
                          <span className={styles.person}>
                            <span className={styles.mark} aria-hidden="true">
                              <Mail size={15} />
                            </span>
                            <span className={styles.personText}>
                              <span className={styles.personName}>
                                {invite.email}
                              </span>
                              <span className={styles.personMeta}>
                                {invite.role}
                                {invite.team_id &&
                                teamNameById.get(invite.team_id)
                                  ? ` · ${teamNameById.get(invite.team_id)}`
                                  : ''}
                                {invite.expires_at ? (
                                  <>
                                    {' · Expires '}
                                    <DateTime
                                      value={invite.expires_at}
                                      relative
                                    />
                                  </>
                                ) : null}
                              </span>
                            </span>
                          </span>
                        }
                      >
                        <Button
                          variant="secondary"
                          type="button"
                          disabled={inviteWrite.pending}
                          onClick={() => void onCancelInvite(invite.id)}
                        >
                          Cancel
                        </Button>
                      </SettingRow>
                    ))}
                  </SettingsCard>
                ) : (
                  <EmptyState
                    compact
                    title="No pending invites"
                    description="Invite someone by email. Links expire in 7 days."
                  />
                )}
                {inviteWrite.error && <FormError message={inviteWrite.error} />}
                {invites.length > 0 && (
                  <div className={styles.foot}>
                    <span role="status">{invites.length} pending</span>
                  </div>
                )}
              </>
            )}

            {activeTab === 'teams' && showTeamsTab && (
              <>
                {teams.length > 0 ? (
                  <SettingsCard>
                    {teams.map((team) => (
                      <SettingRow
                        key={team.id}
                        label={
                          <span className={styles.person}>
                            <span className={styles.mark} aria-hidden="true">
                              <Users size={15} />
                            </span>
                            <span className={styles.personName}>
                              {team.name}
                            </span>
                          </span>
                        }
                      >
                        {canManage && (
                          <IconButton
                            label={`Delete ${team.name}`}
                            onClick={() => void onDeleteTeam(team.id)}
                          >
                            <Trash2 size={15} aria-hidden="true" />
                          </IconButton>
                        )}
                      </SettingRow>
                    ))}
                  </SettingsCard>
                ) : (
                  <EmptyState
                    compact
                    title="No teams yet"
                    description="Group people into teams for filtering."
                  />
                )}
                {teamWrite.error && <FormError message={teamWrite.error} />}
                {teams.length > 0 && (
                  <div className={styles.foot}>
                    <span role="status">
                      {countLabel(teams.length, 'team', 'teams')}
                    </span>
                  </div>
                )}
              </>
            )}
          </SettingsGroup>
        </div>
      </PageBody>

      <Modal
        open={inviteOpen}
        title="Invite people"
        description="Send a sign-in invite that expires in 7 days."
        onClose={() => {
          if (!inviteWrite.pending) setInviteOpen(false);
        }}
      >
        <form
          className={styles.modalForm}
          onSubmit={(event) => void onInvite(event)}
        >
          <Field label="Email" htmlFor="invite-email">
            <Input
              id="invite-email"
              type="email"
              required
              placeholder="kabir@example.com"
              value={inviteEmail}
              onChange={(event) => {
                setInviteEmail(event.target.value);
                inviteWrite.touch();
              }}
            />
          </Field>
          <Field label="Role" htmlFor="invite-role">
            <Select
              id="invite-role"
              value={inviteRole}
              onChange={(event) => {
                const value = event.target.value;
                if (
                  value === 'member' ||
                  value === 'lead' ||
                  value === 'admin' ||
                  value === 'owner'
                ) {
                  setInviteRole(value);
                }
              }}
            >
              {roleOptions().map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </Select>
          </Field>
          {teams.length > 0 && (
            <Field label="Team (optional)" htmlFor="invite-team">
              <Select
                id="invite-team"
                value={inviteTeamId}
                onChange={(event) => setInviteTeamId(event.target.value)}
              >
                <option value="">No team</option>
                {teams.map((team) => (
                  <option key={team.id} value={team.id}>
                    {team.name}
                  </option>
                ))}
              </Select>
            </Field>
          )}
          {inviteWrite.error && <FormError message={inviteWrite.error} />}
          <div className={styles.modalActions}>
            <Button
              variant="secondary"
              type="button"
              disabled={inviteWrite.pending}
              onClick={() => setInviteOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              type="submit"
              pending={inviteWrite.pending}
            >
              Send invite
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={teamOpen}
        title="Add team"
        description="Create a team to group people for filtering."
        onClose={() => {
          if (!teamWrite.pending) setTeamOpen(false);
        }}
      >
        <form
          className={styles.modalForm}
          onSubmit={(event) => void onCreateTeam(event)}
        >
          <Field label="Team name" htmlFor="team-name">
            <Input
              id="team-name"
              type="text"
              required
              maxLength={80}
              placeholder="Platform"
              value={teamName}
              onChange={(event) => {
                setTeamName(event.target.value);
                teamWrite.touch();
              }}
            />
          </Field>
          {teamWrite.error && <FormError message={teamWrite.error} />}
          <div className={styles.modalActions}>
            <Button
              variant="secondary"
              type="button"
              disabled={teamWrite.pending}
              onClick={() => setTeamOpen(false)}
            >
              Cancel
            </Button>
            <Button variant="primary" type="submit" pending={teamWrite.pending}>
              Add team
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={inviteOpen}
        title="Invite people"
        description="Send a sign-in invite that expires in 7 days."
        onClose={() => {
          if (!inviteWrite.pending) setInviteOpen(false);
        }}
      >
        <form
          className={styles.modalForm}
          onSubmit={(event) => void onInvite(event)}
        >
          <Field label="Email" htmlFor="invite-email">
            <Input
              id="invite-email"
              type="email"
              required
              placeholder="kabir@example.com"
              value={inviteEmail}
              onChange={(event) => {
                setInviteEmail(event.target.value);
                inviteWrite.touch();
              }}
            />
          </Field>
          <Field label="Role" htmlFor="invite-role">
            <Select
              id="invite-role"
              value={inviteRole}
              onChange={(event) => {
                const value = event.target.value;
                if (
                  value === 'member' ||
                  value === 'lead' ||
                  value === 'admin' ||
                  value === 'owner'
                ) {
                  setInviteRole(value);
                }
              }}
            >
              {roleOptions().map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </Select>
          </Field>
          {teams.length > 0 && (
            <Field label="Team (optional)" htmlFor="invite-team">
              <Select
                id="invite-team"
                value={inviteTeamId}
                onChange={(event) => setInviteTeamId(event.target.value)}
              >
                <option value="">No team</option>
                {teams.map((team) => (
                  <option key={team.id} value={team.id}>
                    {team.name}
                  </option>
                ))}
              </Select>
            </Field>
          )}
          {inviteWrite.error && <FormError message={inviteWrite.error} />}
          <div className={styles.modalActions}>
            <Button
              variant="secondary"
              type="button"
              disabled={inviteWrite.pending}
              onClick={() => setInviteOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              type="submit"
              pending={inviteWrite.pending}
            >
              Send invite
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={teamOpen}
        title="Add team"
        description="Create a team to group people for filtering."
        onClose={() => {
          if (!teamWrite.pending) setTeamOpen(false);
        }}
      >
        <form
          className={styles.modalForm}
          onSubmit={(event) => void onCreateTeam(event)}
        >
          <Field label="Team name" htmlFor="team-name">
            <Input
              id="team-name"
              type="text"
              required
              maxLength={80}
              placeholder="Platform"
              value={teamName}
              onChange={(event) => {
                setTeamName(event.target.value);
                teamWrite.touch();
              }}
            />
          </Field>
          {teamWrite.error && <FormError message={teamWrite.error} />}
          <div className={styles.modalActions}>
            <Button
              variant="secondary"
              type="button"
              disabled={teamWrite.pending}
              onClick={() => setTeamOpen(false)}
            >
              Cancel
            </Button>
            <Button variant="primary" type="submit" pending={teamWrite.pending}>
              Add team
            </Button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={removeTarget !== null}
        title={removeTarget ? `Remove ${removeTarget.name}` : 'Remove member'}
        description={
          removeTarget
            ? `Remove ${removeTarget.email} from this organization? Their sign-in stops if this is their only organization.`
            : ''
        }
        confirmLabel="Remove member"
        pending={memberWrite.pending}
        error={memberWrite.error}
        onConfirm={() => void onConfirmRemove()}
        onCancel={() => setRemoveTarget(null)}
      />
    </>
  );
}
