import type {
  Action,
  NoteAction,
  PostChanged,
  PostWritten,
} from '@/entities/message';
import { topicOf } from '@/entities/post';
import { ActionCard } from '@/features/chat';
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

function titleOf(action: PostWritten | PostChanged): string {
  if (action.undone_at) return 'Undone';
  if (action.kind === 'post_changed') return action.after.summary;
  return action.after ? WRITTEN_TITLES[action.after.outcome] : 'Writing a post';
}

function PostDone({ action }: { action: PostWritten | PostChanged }) {
  const topic = topicOf(action.before);
  if (action.undone_at) return `“${topic}” is back as it was.`;
  if (action.kind === 'post_written') return topic;
  return action.after.changes.map(({ find, replace }, index) => (
    <WordChanges key={index} before={find} after={replace} />
  ));
}

export function DoneCard({ action }: { action: Action }) {
  if (action.kind === 'post_written' || action.kind === 'post_changed')
    return (
      <ActionCard
        title={titleOf(action)}
        href={withSearchParams('/write', { post: action.target_id })}
      >
        <PostDone action={action} />
      </ActionCard>
    );
  return (
    <ActionCard title={NOTE_TITLES[action.kind]} href="/profile">
      {(action.after ?? action.before)?.text}
    </ActionCard>
  );
}
