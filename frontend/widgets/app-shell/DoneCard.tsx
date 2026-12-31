import type {
  Action,
  Changed,
  NoteAction,
  PostAction,
  PostWritten,
} from '@/entities/message';
import { topicOf } from '@/entities/post';
import { ActionCard } from '@/features/chat';
import { longDayLabel } from '@/shared/lib/date-range';
import { withSearchParams } from '@/shared/lib/search-param';
import { WordChanges } from '@/shared/ui/data/WordChanges';

const NOTE_TITLES: Record<NoteAction['kind'], string> = {
  note_added: 'Kept a note',
  note_changed: 'Changed a note',
  note_forgotten: 'Forgot a note',
};

const WRITTEN_TITLES: Record<
  NonNullable<PostWritten['after']>['outcome'],
  string
> = {
  written: 'Wrote a post',
  asked: 'Needs an answer',
  kept_aside: 'Kept in History, because you changed the post',
  failed: 'Unable to write this post',
};

const PAGES: Record<Changed['after']['page'], (id: string) => string> = {
  post: (id) => withSearchParams('/write', { post: id }),
  profile: () => '/profile',
  settings: () => '/settings',
  people: () => '/people',
  launch: (id) => `/launches/${id}`,
  launches: () => '/launches',
  updates: () => '/updates',
};

function titleOf(action: PostAction): string {
  if (action.undone_at) return 'Undone';
  switch (action.kind) {
    case 'post_changed':
      return action.after.summary;
    case 'post_planned':
      return `Planned for ${longDayLabel(action.after.day)}`;
    case 'post_moved':
      return `Moved to ${longDayLabel(action.after.day)}`;
    case 'post_written':
      return action.after
        ? WRITTEN_TITLES[action.after.outcome]
        : 'Writing a post';
  }
}

function undoneWords(action: PostAction, topic: string): string {
  if (action.kind === 'post_planned') return `“${topic}” is deleted.`;
  if (action.kind !== 'post_moved') return `“${topic}” is back as it was.`;
  return action.before.day
    ? `“${topic}” is back on ${longDayLabel(action.before.day)}.`
    : `“${topic}” has no day again.`;
}

function PostDone({ action }: { action: PostAction }) {
  const topic = topicOf(
    action.kind === 'post_planned' ? action.after : action.before,
  );
  if (action.undone_at) return undoneWords(action, topic);
  if (action.kind !== 'post_changed') return topic;
  return action.after.changes.map(({ find, replace }, index) => (
    <WordChanges key={index} before={find} after={replace} />
  ));
}

export function DoneCard({ action }: { action: Action }) {
  switch (action.kind) {
    case 'note_added':
    case 'note_changed':
    case 'note_forgotten':
      return (
        <ActionCard title={NOTE_TITLES[action.kind]} href="/profile">
          {(action.after ?? action.before)?.text}
        </ActionCard>
      );
    case 'launch_added':
      return (
        <ActionCard
          title="Added a launch"
          href={`/launches/${action.target_id}`}
        >
          {`${action.after.name}, ${longDayLabel(action.after.day)}`}
        </ActionCard>
      );
    case 'changed':
      return (
        <ActionCard
          title={action.undone_at ? 'Undone' : action.after.title}
          href={PAGES[action.after.page](action.target_id)}
          lines
        >
          {action.after.text}
        </ActionCard>
      );
    default:
      return (
        <ActionCard
          title={titleOf(action)}
          href={withSearchParams('/write', { post: action.target_id })}
        >
          <PostDone action={action} />
        </ActionCard>
      );
  }
}
