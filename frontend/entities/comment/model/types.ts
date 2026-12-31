import type { CursorPage } from '@/shared/api/cursor';

export type ReactionKind = 'thumbs_up' | 'heart' | 'laugh' | 'party' | 'eyes';

export type Person = { id: string; name: string };

export type Reaction = { kind: ReactionKind; people: Person[] };

export type RequestState =
  'seen' | 'working' | 'changed' | 'answered' | 'question' | 'failed';

export type Comment = {
  id: string;
  author: Person;
  made_by: 'person' | 'melos';
  text: string;
  request_state: RequestState | null;
  change: { action_id: string; undone_at: string | null } | null;
  reactions: Reaction[];
  edited_at: string | null;
  created_at: string;
};

export type Thread = Comment & {
  quote: string | null;
  quote_start: number | null;
  version_number: number | null;
  done_at: string | null;
  replies: Comment[];
};

export type ThreadPage = CursorPage & { comments: Thread[] };

export const REACTIONS: readonly {
  kind: ReactionKind;
  emoji: string;
  label: string;
}[] = [
  { kind: 'thumbs_up', emoji: '👍', label: 'Thumbs up' },
  { kind: 'heart', emoji: '❤️', label: 'Heart' },
  { kind: 'laugh', emoji: '😄', label: 'Laugh' },
  { kind: 'party', emoji: '🎉', label: 'Party' },
  { kind: 'eyes', emoji: '👀', label: 'Eyes' },
];

export const REQUEST_MARKS: Record<
  RequestState,
  { emoji: string | null; label: string } | null
> = {
  seen: { emoji: '👀', label: 'Seen by Melos' },
  working: { emoji: '👀', label: 'Melos is working on it' },
  changed: { emoji: '✅', label: 'Changed by Melos' },
  answered: null,
  question: { emoji: null, label: 'Needs your answer' },
  failed: { emoji: null, label: 'Couldn’t do it' },
};

export const MOST_COMMENT_CHARACTERS = 400;
export const MOST_QUOTE_CHARACTERS = 160;
