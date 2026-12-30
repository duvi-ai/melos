'use client';

import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';

import { isAdminRole, type Organization } from '@/entities/session';
import { signOut } from '@/features/auth/server';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { Button } from '@/shared/ui/action/Button';
import { DateTime } from '@/shared/ui/data/DateTime';
import { Field } from '@/shared/ui/field/Field';
import { Input } from '@/shared/ui/field/Input';
import { Select } from '@/shared/ui/field/Select';
import { FormError } from '@/shared/ui/form/FormError';
import {
  SettingRow,
  SettingsCard,
  SettingsFields,
  SettingsFoot,
  SettingsForm,
  SettingsGroup,
  SettingsLayout,
  SettingsStack,
} from '@/shared/ui/layout/SettingsSection';
import { Modal } from '@/shared/ui/overlay/Modal';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './SettingsView.module.css';
import { canonicalTimeZone } from './time-zones';

export function SettingsView({
  organization,
  timeZones,
}: {
  organization: Organization;
  timeZones: string[];
}) {
  const router = useRouter();
  const canEdit = isAdminRole(organization.role);
  const isOwner = organization.role === 'owner';

  const saveWrite = useWrite();
  const deleteWrite = useWrite();

  const [name, setName] = useState(organization.name);
  const [timeZone, setTimeZone] = useState(() =>
    canonicalTimeZone(organization.time_zone),
  );
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [confirmName, setConfirmName] = useState('');

  async function onSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await saveWrite.run(
      () =>
        apiFetch(`/organizations/${encodeURIComponent(organization.id)}`, {
          method: 'PATCH',
          body: JSON.stringify({ name, time_zone: timeZone }),
        }),
      'Unable to save settings. Try again.',
      {
        FORBIDDEN: 'Only admins and owners can change organization settings.',
      },
    );
    if (result.ok) router.refresh();
  }

  async function onDelete(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = await deleteWrite.run(
      () =>
        apiFetch(`/organizations/${encodeURIComponent(organization.id)}`, {
          method: 'DELETE',
          body: JSON.stringify({ name: confirmName }),
        }),
      'Unable to delete organization. Try again.',
      {
        FORBIDDEN: 'Type the exact organization name to delete it.',
      },
    );
    if (result.ok) {
      setDeleteOpen(false);
      router.replace('/write');
      router.refresh();
    }
  }

  return (
    <>
      <SiteHeader title="Settings" />
      <PageBody flush layout="settings">
        <SettingsLayout>
          <SettingsStack>
            <SettingsGroup
              heading="Organization"
              description="Name and time zone used for schedules."
            >
              <SettingsCard>
                <SettingsForm onSubmit={(event) => void onSave(event)}>
                  <SettingsFields>
                    <Field label="Name" htmlFor="org-settings-name">
                      <Input
                        id="org-settings-name"
                        type="text"
                        required
                        maxLength={80}
                        readOnly={!canEdit}
                        value={name}
                        onChange={(event) => {
                          setName(event.target.value);
                          saveWrite.touch();
                        }}
                      />
                    </Field>
                    <Field label="Time zone" htmlFor="org-settings-tz">
                      <Select
                        id="org-settings-tz"
                        required
                        disabled={!canEdit}
                        value={timeZone}
                        onChange={(event) => {
                          setTimeZone(event.target.value);
                          saveWrite.touch();
                        }}
                      >
                        {timeZones.map((zone) => (
                          <option key={zone} value={zone}>
                            {zone}
                          </option>
                        ))}
                      </Select>
                    </Field>
                    {saveWrite.error && <FormError message={saveWrite.error} />}
                  </SettingsFields>
                  {canEdit && (
                    <SettingsFoot hint={saveWrite.saved ? 'Saved.' : undefined}>
                      <Button
                        variant="primary"
                        type="submit"
                        pending={saveWrite.pending}
                      >
                        Save changes
                      </Button>
                    </SettingsFoot>
                  )}
                </SettingsForm>
                <SettingRow
                  label="Your role"
                  description={
                    isOwner
                      ? 'Owners hold every permission. Only an owner can change another owner.'
                      : 'Your role decides what you can do in this organization.'
                  }
                >
                  {organization.role}
                </SettingRow>
                <SettingRow label="Created">
                  <DateTime value={organization.created_at} />
                </SettingRow>
              </SettingsCard>
            </SettingsGroup>

            <SettingsGroup heading="Account">
              <SettingsCard>
                <SettingRow
                  label="Sign out"
                  description="End your session on this browser."
                >
                  <Button
                    variant="secondary"
                    type="button"
                    onClick={() => void signOut()}
                  >
                    Sign out
                  </Button>
                </SettingRow>
              </SettingsCard>
            </SettingsGroup>

            {isOwner && (
              <SettingsGroup
                heading="Delete organization"
                description="Deletes members, teams, invites, and jobs for this organization."
              >
                <SettingsCard>
                  <SettingRow
                    label={`Delete ${organization.name}`}
                    description="This cannot be undone."
                  >
                    <Button
                      variant="danger"
                      type="button"
                      onClick={() => {
                        setConfirmName('');
                        deleteWrite.touch();
                        setDeleteOpen(true);
                      }}
                    >
                      Delete organization
                    </Button>
                  </SettingRow>
                </SettingsCard>
              </SettingsGroup>
            )}
          </SettingsStack>
        </SettingsLayout>
      </PageBody>

      <Modal
        open={deleteOpen}
        title={`Delete ${organization.name}`}
        description={`Type ${organization.name} to confirm deleting this organization.`}
        onClose={() => {
          if (!deleteWrite.pending) setDeleteOpen(false);
        }}
      >
        <form
          className={styles.deleteForm}
          onSubmit={(event) => void onDelete(event)}
        >
          <Field label="Organization name" htmlFor="confirm-org-delete">
            <Input
              id="confirm-org-delete"
              type="text"
              required
              value={confirmName}
              onChange={(event) => {
                setConfirmName(event.target.value);
                deleteWrite.touch();
              }}
            />
          </Field>
          {deleteWrite.error && <FormError message={deleteWrite.error} />}
          <div className={styles.deleteActions}>
            <Button
              variant="secondary"
              size="small"
              type="button"
              disabled={deleteWrite.pending}
              onClick={() => setDeleteOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              size="small"
              type="submit"
              pending={deleteWrite.pending}
              disabled={confirmName !== organization.name}
            >
              Delete organization
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
