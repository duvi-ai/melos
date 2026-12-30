'use client';

import { ChevronsUpDown, Plus } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useId, useRef, useState } from 'react';

import { ROLE_LABELS, type MyOrganization } from '@/entities/session';
import { chooseOrganization, createOrganization } from '@/features/auth';
import { anchorBelowStart } from '@/shared/lib/anchor';
import { firstLetter } from '@/shared/lib/first-letter';
import { useWrite } from '@/shared/lib/use-write';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { FormDialog } from '@/shared/ui/overlay/FormDialog';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import styles from './OrganizationSwitcher.module.css';

export function OrganizationSwitcher({
  current,
  organizations,
}: {
  current: MyOrganization;
  organizations: MyOrganization[];
}) {
  const menuId = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const [creating, setCreating] = useState(false);
  const { pending, error, run } = useWrite();
  const others = organizations.filter(({ id }) => id !== current.id);

  async function open(id: string) {
    const result = await run(
      () => chooseOrganization(id),
      'Unable to switch. Try again.',
    );
    if (!result.ok) return;
    menu.current?.hidePopover();
    router.push('/write');
  }

  return (
    <>
      <button
        ref={trigger}
        className={styles.trigger}
        type="button"
        popoverTarget={menuId}
        aria-label={`${current.name}. Switch organization`}
        title={current.name}
      >
        <Tile name={current.name} />
        <span className={styles.name}>{current.name}</span>
        <ChevronsUpDown className={styles.icon} aria-hidden="true" />
      </button>
      <div
        ref={menu}
        id={menuId}
        className={styles.menu}
        popover="auto"
        role="group"
        aria-label="Organization"
        aria-busy={pending || undefined}
        onBeforeToggle={(event) => {
          if (event.newState === 'open')
            anchorBelowStart(event.currentTarget, trigger.current);
        }}
        onToggle={(event) => {
          if (event.newState === 'open')
            event.currentTarget.querySelector('button')?.focus();
        }}
      >
        <div className={styles.current}>
          <Tile name={current.name} />
          <span className={styles.name}>{current.name}</span>
          <span className={styles.role}>{ROLE_LABELS[current.role]}</span>
        </div>
        {others.length > 0 && (
          <div className={styles.group}>
            <p className={styles.heading}>Switch organization</p>
            {others.map((organization) => (
              <button
                key={organization.id}
                className={styles.item}
                type="button"
                disabled={pending}
                onClick={() => void open(organization.id)}
              >
                <Tile name={organization.name} />
                <span className={styles.name}>{organization.name}</span>
                <span className={styles.role}>
                  {ROLE_LABELS[organization.role]}
                </span>
              </button>
            ))}
            {error && <FormError message={error} />}
          </div>
        )}
        <div className={styles.group}>
          <button
            className={styles.item}
            type="button"
            onClick={() => {
              menu.current?.hidePopover();
              setCreating(true);
            }}
          >
            <Plus className={styles.icon} aria-hidden="true" />
            <span className={styles.name}>Create organization</span>
          </button>
        </div>
      </div>
      <OverlayPresence>
        {creating && (
          <CreateDialog
            currentName={current.name}
            onClose={() => setCreating(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}

function Tile({ name }: { name: string }) {
  return (
    <span className={styles.tile} aria-hidden="true">
      {firstLetter(name)}
    </span>
  );
}

function CreateDialog({
  currentName,
  onClose,
}: {
  currentName: string;
  onClose: () => void;
}) {
  const id = useId();
  const router = useRouter();
  const [name, setName] = useState('');
  const { pending, error, run, touch } = useWrite();

  async function create() {
    const result = await run(
      () => createOrganization(name),
      'Unable to create the organization. Try again.',
    );
    if (!result.ok) return;
    onClose();
    router.push('/write');
  }

  return (
    <FormDialog
      title="Create organization"
      description={`Posts, updates, chat and people stay separate from ${currentName}.`}
      submitLabel="Create organization"
      pending={pending}
      error={error}
      onSubmit={create}
      onClose={onClose}
    >
      <FormField
        id={id}
        label="Name"
        type="text"
        autoComplete="organization"
        placeholder="Acme"
        maxLength={80}
        value={name}
        onChange={(value) => {
          setName(value);
          touch();
        }}
      />
    </FormDialog>
  );
}
