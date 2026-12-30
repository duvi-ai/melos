import type { CursorPage } from '@/shared/api/cursor';

export type ReactionKind = 'thumbs_up' | 'heart' | 'laugh' | 'party' | 'eyes';

type Person = { id: string; name: string };

export type Reaction = { kind: ReactionKind; people: Person[] };

export type Comment = {
  id: string;
  author: Person;
  text: string;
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

export const MOST_COMMENT_CHARACTERS = 400;
export const MOST_QUOTE_CHARACTERS = 160;
