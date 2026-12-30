import { readMembers } from '@/entities/member/server';
import { readComments } from '@/entities/comment/server';
import { readPostFilters, type Post, type PostPage } from '@/entities/post';
import { readHistory, readPost, readPosts } from '@/entities/post/server';
import { readCurrent } from '@/entities/session/server';
import { todayKey } from '@/shared/lib/date-range';
import { isUuid } from '@/shared/lib/uuid';
import { readSideTab, WriteView, type OpenedPost } from '@/views/write';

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
  const open = async (): Promise<OpenedPost | null> => {
    const id = asked ?? (filters.days && nearest(await reading, today));
    const post: Post | null = id ? await readPost(organization.id, id) : null;
    if (!post) return null;

    const tab = readSideTab(params.tab, post, me.id);
    const [comments, history] = await Promise.all([
      readComments(organization.id, post.id),
      tab === 'history' ? readHistory(organization.id, post.id) : null,
    ]);
    return { post, tab, comments, history };
  };
  const [first, members, opened] = await Promise.all([
    reading,
    readMembers(organization.id, null),
    open(),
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
