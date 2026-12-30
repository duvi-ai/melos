'use client';

import { membersPath, type Member, type MemberPage } from '@/entities/member';
import type { MyOrganization } from '@/entities/session';
import type { Team } from '@/entities/team';
import { useSignal } from '@/features/live-updates';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { counted } from '@/shared/lib/format';
import { ListMore } from '@/shared/ui/data/ListMore';
import { RowList } from '@/shared/ui/data/Row';
import { SearchEmpty } from '@/shared/ui/data/SearchEmpty';
import { SearchField } from '@/shared/ui/data/SearchField';
import { SettingsCard } from '@/shared/ui/layout/SettingsSection';
import { MemberRow } from './MemberRow';
import styles from './people.module.css';

const FEW_PEOPLE = 12;

export function MemberList({
  organization,
  personId,
  first,
  teams,
  query,
}: {
  organization: MyOrganization;
  personId: string;
  first: MemberPage;
  teams: Team[];
  query: string | null;
}) {
  const page = useCursorPage<Member, MemberPage>({
    first,
    select: ({ members }) => members,
    identify: (member) => member.user_id,
    path: (cursor) => membersPath(organization.id, { query, cursor }),
    fallbackError: 'Unable to load more people. Try again.',
  });
  useSignal('member', page.revalidate);

  const many = first.has_more || page.items.length > FEW_PEOPLE;

  return (
    <div className={styles.list}>
      {(many || query) && <SearchField label="Search people" />}
      {page.items.length === 0 && query ? (
        <SearchEmpty q={query} what="people" dated={false} />
      ) : (
        <SettingsCard>
          <RowList>
            {page.items.map((member) => (
              <MemberRow
                key={member.user_id}
                organization={organization}
                member={member}
                self={member.user_id === personId}
                teams={teams}
              />
            ))}
          </RowList>
        </SettingsCard>
      )}
      <ListMore
        more={page.cursor !== null}
        pending={page.pending}
        error={page.error}
        onMore={() => void page.loadMore()}
      />
      {!page.cursor && page.items.length > 0 && (
        <p className={styles.count}>
          {counted(page.items.length, 'person', 'people')}
        </p>
      )}
    </div>
  );
}
