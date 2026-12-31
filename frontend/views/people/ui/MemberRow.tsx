'use client';

import { useState } from 'react';

import type { Member } from '@/entities/member';
import {
  ROLE_LABELS,
  rolesGivenBy,
  type MyOrganization,
} from '@/entities/session';
import type { Team } from '@/entities/team';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { RowMenu, type RowMenuItem } from '@/shared/ui/action/RowMenu';
import { Avatar } from '@/shared/ui/data/Avatar';
import { Row } from '@/shared/ui/data/Row';
import { Select } from '@/shared/ui/field/Select';
import { FormError } from '@/shared/ui/form/FormError';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { MoveDialog } from './MoveDialog';
import styles from './people.module.css';

export function MemberRow({
  organization,
  member,
  self,
  teams,
}: {
  organization: MyOrganization;
  member: Member;
  self: boolean;
  teams: Team[];
}) {
  const [moving, setMoving] = useState(false);
  const { pending, error, run } = useWrite();
  const path = `/organizations/${organization.id}/members/${member.user_id}`;
  const roles = rolesGivenBy(organization.role);
  const manages = !self && roles.includes(member.role);
  const team = teams.find(({ id }) => id === member.team_id);

  const detail = [
    member.job_title || member.email,
    team?.name,
    member.agents.join(', ') || 'No agent yet',
  ]
    .filter(Boolean)
    .join(' · ');

  const items: RowMenuItem[] = [];
  if (teams.length > 0)
    items.push({ label: 'Move to a team', onSelect: () => setMoving(true) });
  if (manages)
    items.push({
      label: `Remove from ${organization.name}`,
      title: `Remove ${member.name}?`,
      description: `${member.name} can no longer open ${organization.name}. Posts already written stay.`,
      confirmLabel: `Remove ${member.name}`,
      failure: 'Unable to remove this person. Try again.',
      action: () => apiFetch(path, { method: 'DELETE' }),
    });

  function changeRole(role: string) {
    void run(
      () => apiFetch(path, { method: 'PATCH', body: JSON.stringify({ role }) }),
      'Unable to change the role. Try again.',
    );
  }

  return (
    <>
      <Row
        mark={<Avatar id={member.user_id} name={member.name} />}
        name={member.name}
        detail={<span className={styles.detail}>{detail}</span>}
      >
        {manages ? (
          <Select
            className={styles.role}
            aria-label={`Role of ${member.name}`}
            aria-busy={pending || undefined}
            disabled={pending}
            value={member.role}
            onChange={(event) => changeRole(event.target.value)}
          >
            {roles.map((role) => (
              <option key={role} value={role}>
                {ROLE_LABELS[role]}
              </option>
            ))}
          </Select>
        ) : self ? (
          `You, ${ROLE_LABELS[member.role].toLowerCase()}`
        ) : (
          ROLE_LABELS[member.role]
        )}
        {(manages || (self && roles.length > 0)) && items.length > 0 && (
          <RowMenu label={`Options for ${member.name}`} items={items} />
        )}
      </Row>
      {error && (
        <div className={styles.error}>
          <FormError message={error} />
        </div>
      )}
      <OverlayPresence>
        {moving && (
          <MoveDialog
            path={path}
            member={member}
            teams={teams}
            onClose={() => setMoving(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
