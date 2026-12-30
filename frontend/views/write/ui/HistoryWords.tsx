import type { HistoryEntry, PostSave } from '@/entities/post';
import { longDayLabel } from '@/shared/lib/date-range';
import { DateTime } from '@/shared/ui/data/DateTime';

function SaveWords({
  save,
  source,
}: {
  save: PostSave;
  source: PostSave | undefined;
}) {
  if (save.request) return save.request;
  if (save.based_on === null) return 'Wrote the text';
  if (save.based_on === save.version_number - 1) return 'Edited the text';
  if (!source) return 'Went back to an earlier text';
  return (
    <>
      Went back to the text from <DateTime value={source.created_at} recent />
    </>
  );
}

function movedWords(from: string | null, to: string | null): string {
  if (!to) return 'Took it off its day';
  if (!from) return `Planned it for ${longDayLabel(to)}`;
  return `Moved it from ${longDayLabel(from)} to ${longDayLabel(to)}`;
}

export function HistoryWords({
  entry,
  source,
}: {
  entry: HistoryEntry;
  source: PostSave | undefined;
}) {
  switch (entry.kind) {
    case 'version':
      return <SaveWords save={entry} source={source} />;
    case 'planned':
      return entry.to_day
        ? `Started it for ${longDayLabel(entry.to_day)}`
        : 'Started it';
    case 'moved':
      return movedWords(entry.from_day, entry.to_day);
    case 'copied':
      return 'Copied it';
    case 'posted':
      return 'Posted it';
    case 'not_posted':
      return 'Marked it as not posted';
    case 'deleted':
      return 'Deleted it';
    case 'recovered':
      return 'Brought it back';
    case 'comment_done':
      return 'Marked a comment as done';
  }
}
