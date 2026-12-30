import { readMembers } from '@/entities/member/server';
import { readPostFilters, type PostPage } from '@/entities/post';
import { readPost, readPosts } from '@/entities/post/server';
import { readCurrent } from '@/entities/session/server';
import { todayKey } from '@/shared/lib/date-range';
import { isUuid } from '@/shared/lib/uuid';
import { WriteView } from '@/views/write';

function nearest({ posts }: PostPage, today: string): string | undefined {
  return (posts.find(({ day }) => day && day >= today) ?? posts.at(-1))?.id;
}

export default async function WritePage({ searchParams }: PageProps<'/write'>) {
  const [params, current] = await Promise.all([searchParams, readCurrent()]);
  if (!current?.organization) return null;

  const { me, organization } = current;
  const today = todayKey(me.time_zone);
  const filters = readPostFilters(params, me.id, today);
  const asked = isUuid(params.post) ? params.post : null;
  const reading = readPosts(organization.id, filters);
  const suggested = async () => {
    const id = filters.days && nearest(await reading, today);
    return id ? readPost(organization.id, id) : null;
  };
  const [first, members, opened] = await Promise.all([
    reading,
    readMembers(organization.id, null),
    asked ? readPost(organization.id, asked) : suggested(),
  ]);

  return (
    <WriteView
      key={organization.id}
      organizationId={organization.id}
      personId={me.id}
      filters={filters}
      alone={members.members.length < 2}
      today={today}
      first={first}
      opened={opened}
      asked={asked !== null}
      welcome={params.welcome === undefined ? null : organization.name}
    />
  );
}
