'use client';

import { useId, useState } from 'react';

import {
  ROLE_DESCRIPTIONS,
  ROLE_LABELS,
  rolesGivenBy,
  type MyOrganization,
  type Role,
} from '@/entities/session';
import { isApiError } from '@/shared/api/api-error';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Field } from '@/shared/ui/field/Field';
import { Select } from '@/shared/ui/field/Select';
import { Textarea } from '@/shared/ui/field/Textarea';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';
import styles from './people.module.css';

const FAILURE = 'Unable to send this invite. Try again.';

function addressesIn(text: string): string[] {
  return [...new Set(text.split(/[\s,;]+/).filter(Boolean))];
}

export function InviteDialog({
  organization,
  onClose,
}: {
  organization: MyOrganization;
  onClose: () => void;
}) {
  const id = useId();
  const [emails, setEmails] = useState('');
  const [role, setRole] = useState<Role>('member');
  const { pending, error, run, touch, fail } = useWrite();

  async function send() {
    const waiting = addressesIn(emails);
    const failed: string[] = [];
    const reasons: string[] = [];
    const result = await run(async () => {
      for (const email of waiting) {
        try {
          await apiFetch(`/organizations/${organization.id}/invites`, {
            method: 'POST',
            body: JSON.stringify({ email, role }),
          });
        } catch (error) {
          failed.push(email);
          reasons.push(
            `${email}: ${isApiError(error) ? error.message : FAILURE}`,
          );
        }
      }
    }, FAILURE);
    if (!result.ok) return;
    if (failed.length === 0) {
      onClose();
      return;
    }
    setEmails(failed.join(', '));
    fail(reasons.join('\n'));
  }

  return (
    <FormDialog
      title="Invite people"
      submitLabel="Send invite"
      pending={pending}
      error={error}
      onSubmit={send}
      onClose={onClose}
    >
      <Field
        label="Emails"
        htmlFor={`${id}-emails`}
        hint="Separate addresses with commas."
      >
        <Textarea
          id={`${id}-emails`}
          rows={2}
          required
          spellCheck={false}
          placeholder="person@company.com, another@company.com"
          value={emails}
          onChange={(event) => {
            setEmails(event.target.value);
            touch();
          }}
        />
      </Field>
      <Field label="Role" htmlFor={`${id}-role`} hint={ROLE_DESCRIPTIONS[role]}>
        <Select
          id={`${id}-role`}
          value={role}
          onChange={(event) => {
            const chosen = rolesGivenBy(organization.role).find(
              (given) => given === event.target.value,
            );
            if (chosen) setRole(chosen);
            touch();
          }}
        >
          {rolesGivenBy(organization.role).map((given) => (
            <option key={given} value={given}>
              {ROLE_LABELS[given]}
            </option>
          ))}
        </Select>
      </Field>
      <p className={styles.note}>Each link works once and expires in 7 days.</p>
    </FormDialog>
  );
}
