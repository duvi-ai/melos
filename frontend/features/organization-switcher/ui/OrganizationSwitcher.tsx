'use client';

import { Check, ChevronsUpDown, LogOut, Plus } from 'lucide-react';
import { useRouter } from 'next/navigation';
import {
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react';

import type { MyOrganization, Organization } from '@/entities/session';
import { Button } from '@/shared/ui/action/Button';
import { Form } from '@/shared/ui/form/Form';
import { FormError } from '@/shared/ui/form/FormError';
import { FormField } from '@/shared/ui/form/FormField';
import { Modal } from '@/shared/ui/overlay/Modal';
import styles from './OrganizationSwitcher.module.css';

function orgInitial(name: string): string {
  return name.trim().charAt(0).toUpperCase() || '?';
}

export function OrganizationSwitcher({
  current,
  organizations,
  onSwitch: switchOrg,
  onCreate: createOrg,
  onSignOut,
}: {
  current: MyOrganization;
  organizations: MyOrganization[];
  onSwitch: (
    organizationId: string,
  ) => Promise<{ ok: true } | { ok: false; message: string }>;
  onCreate: (
    name: string,
    timeZone: string,
  ) => Promise<
    { ok: true; data: Organization } | { ok: false; message: string }
  >;
  onSignOut: () => Promise<void>;
}) {
  const router = useRouter();
  const menuId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [switchError, setSwitchError] = useState<string | null>(null);
  const [switching, setSwitching] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [orgName, setOrgName] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const others = organizations.filter((org) => org.id !== current.id);

  useEffect(() => {
    if (!open) return;
    panelRef.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus();

    function onPointer(event: PointerEvent) {
      if (
        event.target instanceof Node &&
        !rootRef.current?.contains(event.target)
      ) {
        setOpen(false);
      }
    }
    document.addEventListener('pointerdown', onPointer);
    return () => document.removeEventListener('pointerdown', onPointer);
  }, [open]);

  function toggle(next: boolean) {
    setOpen(next);
    setSwitchError(null);
  }

  function close() {
    toggle(false);
    triggerRef.current?.focus();
  }

  function openWithArrows(event: KeyboardEvent<HTMLButtonElement>) {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      toggle(true);
    }
  }

  function onPanelKey(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      close();
      return;
    }
    if (event.key === 'Tab') {
      toggle(false);
      return;
    }

    const items = Array.from(
      panelRef.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ??
        [],
    );
    const active = document.activeElement;
    const at = active instanceof HTMLElement ? items.indexOf(active) : -1;
    const move = (index: number) => {
      event.preventDefault();
      items.at((index + items.length) % items.length)?.focus();
    };

    if (event.key === 'ArrowDown') move(at + 1);
    if (event.key === 'ArrowUp') move(at < 0 ? -1 : at - 1);
    if (event.key === 'Home' && at >= 0) move(0);
    if (event.key === 'End' && at >= 0) move(-1);
  }

  async function onSwitch(organizationId: string) {
    if (organizationId === current.id) {
      close();
      return;
    }
    setSwitchError(null);
    setSwitching(true);
    const result = await switchOrg(organizationId);
    setSwitching(false);
    if (!result.ok) {
      setSwitchError(result.message);
      return;
    }
    toggle(false);
    router.refresh();
  }

  async function onCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setPending(true);
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
    const result = await createOrg(orgName, tz);
    setPending(false);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    setOrgName('');
    setModalOpen(false);
    router.refresh();
  }

  return (
    <div className={styles.root} ref={rootRef}>
      <button
        ref={triggerRef}
        type="button"
        className={styles.trigger}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        aria-label={`${current.name}. Switch organization`}
        title={current.name}
        onClick={() => toggle(!open)}
        onKeyDown={openWithArrows}
      >
        <span className={styles.tile} aria-hidden="true">
          {orgInitial(current.name)}
        </span>
        <span className={styles.name}>{current.name}</span>
        <ChevronsUpDown
          size={14}
          className={styles.chevron}
          aria-hidden="true"
        />
      </button>

      {open && (
        <div
          ref={panelRef}
          id={menuId}
          role="menu"
          aria-label="Organization"
          aria-busy={switching || undefined}
          className={styles.menu}
          onKeyDown={onPanelKey}
        >
          <div role="group" aria-label={current.name}>
            <div className={styles.current} role="none">
              <span
                className={styles.tile}
                data-large="true"
                aria-hidden="true"
              >
                {orgInitial(current.name)}
              </span>
              <span className={styles.currentText}>
                <span className={styles.currentTitle}>{current.name}</span>
                <span className={styles.currentRole}>{current.role}</span>
              </span>
              <Check size={14} className={styles.check} aria-hidden="true" />
            </div>
          </div>

          {others.length > 0 && (
            <>
              <hr className={styles.divider} />
              <div role="group" aria-labelledby={`${menuId}-switch`}>
                <p
                  id={`${menuId}-switch`}
                  className={styles.groupLabel}
                  role="none"
                >
                  Switch organization
                </p>
                {others.map((org) => (
                  <button
                    key={org.id}
                    type="button"
                    role="menuitem"
                    tabIndex={-1}
                    disabled={switching}
                    className={styles.item}
                    onClick={() => void onSwitch(org.id)}
                  >
                    <span className={styles.tile} aria-hidden="true">
                      {orgInitial(org.name)}
                    </span>
                    <span className={styles.itemName}>{org.name}</span>
                    <span className={styles.itemRole}>{org.role}</span>
                  </button>
                ))}
              </div>
            </>
          )}

          {switchError && (
            <p className={styles.error} role="alert">
              {switchError}
            </p>
          )}

          <hr className={styles.divider} />
          <button
            type="button"
            role="menuitem"
            tabIndex={-1}
            className={styles.item}
            onClick={() => {
              toggle(false);
              setError(null);
              setModalOpen(true);
            }}
          >
            <Plus size={14} className={styles.itemIcon} aria-hidden="true" />
            <span className={styles.itemName}>New organization</span>
          </button>
          <button
            type="button"
            role="menuitem"
            tabIndex={-1}
            className={styles.item}
            onClick={() => {
              toggle(false);
              void onSignOut();
            }}
          >
            <LogOut size={14} className={styles.itemIcon} aria-hidden="true" />
            <span className={styles.itemName}>Sign out</span>
          </button>
        </div>
      )}

      <Modal
        open={modalOpen}
        title="New organization"
        description="Give your organization a name."
        onClose={() => {
          if (!pending) setModalOpen(false);
        }}
      >
        <Form onSubmit={(event) => void onCreate(event)}>
          <FormField
            id="new-org-name"
            label="Organization name"
            type="text"
            placeholder="Acme"
            maxLength={80}
            value={orgName}
            onChange={(value) => {
              setOrgName(value);
              if (error) setError(null);
            }}
          />
          {error && <FormError message={error} />}
          <div className={styles.modalActions}>
            <Button
              variant="secondary"
              type="button"
              disabled={pending}
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </Button>
            <Button variant="primary" type="submit" pending={pending}>
              Create organization
            </Button>
          </div>
        </Form>
      </Modal>
    </div>
  );
}
