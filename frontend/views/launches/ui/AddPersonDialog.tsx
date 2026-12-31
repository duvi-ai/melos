'use client';

import { useId } from 'react';

import { usePeopleSearch, type MemberPage } from '@/entities/member';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Avatar } from '@/shared/ui/data/Avatar';
import { Row, RowList } from '@/shared/ui/data/Row';
import { Input } from '@/shared/ui/field/Input';
import { FormError } from '@/shared/ui/form/FormError';
import { Modal } from '@/shared/ui/overlay/Modal';
import styles from './launches.module.css';

const MOST_SHOWN = 6;

export function AddPersonDialog({
  organizationId,
  path,
  personId,
  taken,
  members: first,
  onClose,
}: {
  organizationId: string;
  path: string;
  personId: string;
  taken: string[];
  members: MemberPage;
  onClose: () => void;
}) {
  const id = useId();
  const { text, setText, members } = usePeopleSearch(organizationId, first);
  const { pending, error, run, touch } = useWrite();
  const free = members.filter(({ user_id }) => !taken.includes(user_id));

  async function add(userId: string) {
    const result = await run(
      () =>
        apiFetch(path, {
          method: 'POST',
          body: JSON.stringify({ user_id: userId }),
        }),
      'Unable to add them. Try again.',
    );
    if (result.ok) onClose();
  }

  return (
    <Modal
      open
      title="Add someone"
      description="Melos finds the part only they can tell and writes a draft."
      onClose={onClose}
    >
      <div className={styles.found} aria-busy={pending || undefined}>
        <Input
          id={id}
          type="search"
          aria-label="Find a person"
          placeholder="Find a person"
          autoComplete="off"
          value={text}
          onChange={(event) => {
            setText(event.target.value);
            touch();
          }}
        />
        {error && <FormError message={error} />}
        <RowList>
          {free.slice(0, MOST_SHOWN).map((member) => (
            <Row
              key={member.user_id}
              mark={<Avatar id={member.user_id} name={member.name} />}
              name={member.user_id === personId ? 'You' : member.name}
              detail={member.job_title || member.email}
              onOpen={() => void add(member.user_id)}
            />
          ))}
        </RowList>
        {free.length === 0 && (
          <p className={styles.none}>
            {text.trim()
              ? 'Nobody by that name is free to add.'
              : 'Everyone already has a part.'}
          </p>
        )}
      </div>
    </Modal>
  );
}
