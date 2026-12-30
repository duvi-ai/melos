'use client';

import { useId, useState } from 'react';

import type { Member } from '@/entities/member';
import type { Team } from '@/entities/team';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Field } from '@/shared/ui/field/Field';
import { Select } from '@/shared/ui/field/Select';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';

export function MoveDialog({
  path,
  member,
  teams,
  onClose,
}: {
  path: string;
  member: Member;
  teams: Team[];
  onClose: () => void;
}) {
  const id = useId();
  const [teamId, setTeamId] = useState(member.team_id ?? '');
  const { pending, error, run, touch } = useWrite();

  async function move() {
    const result = await run(
      () =>
        apiFetch(path, {
          method: 'PATCH',
          body: JSON.stringify({ team_id: teamId || null }),
        }),
      'Unable to move this person. Try again.',
    );
    if (result.ok) onClose();
  }

  return (
    <FormDialog
      title={`Move ${member.name}`}
      submitLabel="Move"
      pending={pending}
      error={error}
      onSubmit={move}
      onClose={onClose}
    >
      <Field label="Team" htmlFor={id}>
        <Select
          id={id}
          value={teamId}
          onChange={(event) => {
            setTeamId(event.target.value);
            touch();
          }}
        >
          <option value="">No team</option>
          {teams.map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </Select>
      </Field>
    </FormDialog>
  );
}
