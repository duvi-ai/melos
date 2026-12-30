'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';

import type { InviteLook } from '@/entities/session';
import { acceptInvite, lookUpInvite } from '@/features/auth/server';
import { Button } from '@/shared/ui/action/Button';
import { FormError } from '@/shared/ui/form/FormError';
import { Callout } from '@/shared/ui/status/Callout';
import { Spinner } from '@/shared/ui/status/Spinner';
import { AuthShell, StatusBadge } from '@/widgets/auth-shell';
import styles from './JoinView.module.css';

function readHashToken(): string | null {
  if (typeof window === 'undefined') return null;
  const hash = window.location.hash;
  if (!hash) return null;
  return new URLSearchParams(hash.slice(1)).get('token');
}

export function JoinView() {
  const router = useRouter();
  const startedRef = useRef(false);
  const [token, setToken] = useState<string | null>(null);
  const [invite, setInvite] = useState<InviteLook | null>(null);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    function openFromHash() {
      const found = readHashToken();
      if (!found) {
        if (!startedRef.current) {
          queueMicrotask(() => {
            setError('This invite link is missing a token.');
            setLoading(false);
          });
        }
        return;
      }
      startedRef.current = true;
      window.history.replaceState(
        null,
        '',
        `${window.location.pathname}${window.location.search}`,
      );
      queueMicrotask(() => {
        setError(null);
        setLoading(true);
        setToken(found);
      });
      void lookUpInvite(found).then((result) => {
        if (result.ok) {
          setInvite(result.data);
          setError(null);
        } else {
          setInvite(null);
          setError(result.message);
        }
        setLoading(false);
      });
    }

    openFromHash();
    window.addEventListener('hashchange', openFromHash);
    return () => window.removeEventListener('hashchange', openFromHash);
  }, []);

  async function onAccept() {
    if (!token) return;
    setError(null);
    setPending(true);
    const result = await acceptInvite(token);
    setPending(false);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    router.replace(result.data.redirectTo);
    router.refresh();
  }

  if (loading) {
    return (
      <AuthShell title="Opening invite" lede="Checking your invite link.">
        <div className={styles.loading}>
          <Spinner />
        </div>
      </AuthShell>
    );
  }

  if (!invite) {
    return (
      <AuthShell
        badge={<StatusBadge tone="danger" />}
        title="Invite unavailable"
        lede={error ?? 'This invite has expired or was already used.'}
        alt={<Link href="/sign-in">Go to sign in</Link>}
      />
    );
  }

  return (
    <AuthShell
      title={`Join ${invite.organization_name}`}
      lede={
        invite.invited_by_name
          ? `${invite.invited_by_name} invited ${invite.email} as ${invite.role}.`
          : `You were invited as ${invite.email} (${invite.role}).`
      }
    >
      <div className={styles.stack}>
        <Callout
          tone="info"
          title={`Accepting signs you in as ${invite.email}.`}
        />
        {error && <FormError message={error} />}
        <Button
          variant="primary"
          size="large"
          block
          pending={pending}
          type="button"
          onClick={() => void onAccept()}
        >
          Join {invite.organization_name}
        </Button>
      </div>
    </AuthShell>
  );
}
