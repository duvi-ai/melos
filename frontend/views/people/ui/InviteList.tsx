'use client';

import { Mail } from 'lucide-react';

import { invitesPath, type Invite, type InvitePage } from '@/entities/invite';
import { ROLE_LABELS } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { RowMenu } from '@/shared/ui/action/RowMenu';
import { DateTime } from '@/shared/ui/data/DateTime';
import { ListMore } from '@/shared/ui/data/ListMore';
import { Row, RowList } from '@/shared/ui/data/Row';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { SettingsCard } from '@/shared/ui/layout/SettingsSection';
import styles from './people.module.css';

export function InviteList({
  organizationId,
  first,
}: {
  organizationId: string;
  first: InvitePage;
}) {
  const path = `/organizations/${organizationId}/invites`;
  const page = useCursorPage<Invite, InvitePage>({
    first,
    select: ({ invites }) => invites,
    identify: (invite) => invite.id,
    path: (cursor) => invitesPath(organizationId, cursor),
    fallbackError: 'Unable to load more invites. Try again.',
  });

  if (page.items.length === 0)
    return (
      <SettingsCard>
        <EmptyState
          compact
          title="No invites waiting"
          description="People you invite show here until they join."
        />
      </SettingsCard>
    );

  return (
    <div className={styles.list}>
      <SettingsCard>
        <RowList>
          {page.items.map((invite) => (
            <Row
              key={invite.id}
              mark={
                <span className={styles.mark} aria-hidden="true">
                  <Mail />
                </span>
              }
              name={invite.email}
              detail={
                <>
                  {ROLE_LABELS[invite.role]}, invited{' '}
                  <DateTime value={invite.created_at} relative />
                </>
              }
            >
              <RowMenu
                label={`Options for ${invite.email}`}
                items={[
                  {
                    label: 'Resend',
                    title: `Send the invite to ${invite.email} again?`,
                    description:
                      'The new link works for 7 days, and the old one stops working.',
                    confirmLabel: 'Send again',
                    failure: 'Unable to send this invite. Try again.',
                    danger: false,
                    action: () =>
                      apiFetch(path, {
                        method: 'POST',
                        body: JSON.stringify({
                          email: invite.email,
                          role: invite.role,
                          team_id: invite.team_id,
                        }),
                      }),
                  },
                  {
                    label: 'Delete invite',
                    title: `Delete the invite to ${invite.email}?`,
                    description: 'The link in the email stops working.',
                    confirmLabel: 'Delete invite',
                    failure: 'Unable to delete this invite. Try again.',
                    action: () =>
                      apiFetch(`${path}/${invite.id}`, { method: 'DELETE' }),
                  },
                ]}
              />
            </Row>
          ))}
        </RowList>
      </SettingsCard>
      <ListMore
        more={page.cursor !== null}
        pending={page.pending}
        error={page.error}
        onMore={() => void page.loadMore()}
      />
    </div>
  );
}
