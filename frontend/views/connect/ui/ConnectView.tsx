'use client';

import Link from 'next/link';
import { useId, useState } from 'react';

import { apiFetch } from '@/shared/api/browser';
import { ApiError } from '@/shared/api/api-error';
import { Button } from '@/shared/ui/action/Button';
import { Field } from '@/shared/ui/field/Field';
import { Select } from '@/shared/ui/field/Select';
import { FormError } from '@/shared/ui/form/FormError';
import { AuthShell, StatusBadge } from '@/widgets/auth-shell';
import styles from './ConnectView.module.css';

export type ConnectOrganization = {
  id: string;
  name: string;
};

export type ConnectRequestData = {
  client_id: string;
  client_name: string;
  client_host: string;
  scope: string;
  expires_at: string;
  organizations: ConnectOrganization[];
};

export function ConnectView({
  requestId,
  initial,
  initialError,
}: {
  requestId: string;
  initial?: ConnectRequestData | null;
  initialError?: string | null;
}) {
  const orgFieldId = useId();
  const [organizationId, setOrganizationId] = useState(
    initial?.organizations[0]?.id ?? '',
  );
  const [pending, setPending] = useState<'allow' | 'cancel' | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!initial) {
    return (
      <AuthShell
        badge={<StatusBadge tone="danger" />}
        title="Request unavailable"
        lede={
          initialError ?? 'This connection request expired or was already used.'
        }
        alt={<Link href="/write">Go to Melos</Link>}
      />
    );
  }

  const showSeparateName =
    initial.client_name.trim().toLowerCase() !==
    initial.client_host.trim().toLowerCase();
  const hasOrganizations = initial.organizations.length > 0;
  const singleOrganization =
    initial.organizations.length === 1 ? initial.organizations[0] : null;

  async function decide(action: 'allow' | 'cancel') {
    setError(null);
    setPending(action);
    try {
      const payload =
        action === 'allow'
          ? { action, organization_id: organizationId }
          : { action };
      const result = await apiFetch<{ redirect_to: string }>(
        `/connect/${encodeURIComponent(requestId)}`,
        {
          method: 'POST',
          body: JSON.stringify(payload),
        },
      );
      window.location.assign(result.redirect_to);
    } catch (caught) {
      setPending(null);
      if (caught instanceof ApiError) {
        setError(caught.message);
      } else {
        setError('Unable to finish that request. Try again.');
      }
    }
  }

  return (
    <AuthShell
      title="Connect coding agent"
      lede={`${initial.client_host} wants access to your Melos updates.`}
    >
      <div className={styles.stack}>
        <section className={styles.card} aria-label="Connection details">
          <div className={styles.identity}>
            <p className={styles.host}>{initial.client_host}</p>
            {showSeparateName && (
              <p className={styles.clientName}>
                Calls itself {initial.client_name}
              </p>
            )}
          </div>

          {hasOrganizations ? (
            singleOrganization ? (
              <Field label="Organization">
                <p className={styles.orgValue}>{singleOrganization.name}</p>
              </Field>
            ) : (
              <Field label="Organization" htmlFor={orgFieldId}>
                <Select
                  id={orgFieldId}
                  value={organizationId}
                  onChange={(event) => setOrganizationId(event.target.value)}
                  disabled={pending !== null}
                >
                  {initial.organizations.map((org) => (
                    <option key={org.id} value={org.id}>
                      {org.name}
                    </option>
                  ))}
                </Select>
              </Field>
            )
          ) : (
            <p className={styles.note}>
              You are not in any organization yet. Create or join one before
              connecting an agent.
            </p>
          )}

          <div>
            <p className={styles.sectionTitle}>What it may do</p>
            <ul className={styles.list}>
              <li>Send updates as you</li>
              <li>List feature names in use</li>
              <li>Search updates in the selected organization</li>
            </ul>
          </div>

          <p className={styles.note}>
            It cannot read chats or notes, write posts, invite people, or change
            settings.
          </p>
        </section>

        {error && <FormError message={error} />}

        <div className={styles.actions}>
          <Button
            variant="secondary"
            size="large"
            pending={pending === 'cancel'}
            disabled={pending !== null && pending !== 'cancel'}
            onClick={() => void decide('cancel')}
          >
            Cancel
          </Button>
          <Button
            variant="primary"
            size="large"
            pending={pending === 'allow'}
            disabled={
              !hasOrganizations || (pending !== null && pending !== 'allow')
            }
            onClick={() => void decide('allow')}
          >
            Allow
          </Button>
        </div>
      </div>
    </AuthShell>
  );
}
