import type { CursorPage } from '@/shared/api/cursor';

type ActionBase = { id: string; target_id: string; undone_at: string | null };

export type NoteAction = ActionBase & {
  kind: 'note_added' | 'note_changed' | 'note_forgotten';
  before: { text: string } | null;
  after: { text: string } | null;
};

export type PostWritten = ActionBase & {
  kind: 'post_written';
  before: { topic: string; version_id: string | null };
  after: {
    outcome: 'written' | 'asked' | 'kept_aside' | 'failed';
    version_id?: string;
  } | null;
};

export type PostChanged = ActionBase & {
  kind: 'post_changed';
  before: { topic: string; version_id: string };
  after: {
    summary: string;
    version_id: string;
    changes: { find: string; replace: string }[];
  };
};

export type Action = NoteAction | PostWritten | PostChanged;

export type Message = {
  id: string;
  role: 'person' | 'agent';
  text: string;
  reply_id: string | null;
  failed: boolean;
  actions: Action[];
  created_at: string;
};

export type MessagePage = CursorPage & {
  messages: Message[];
  opened_at: string | null;
};

export type Writing = {
  message_id: string;
  number: number;
  doing: string | null;
  text: string;
};

export type WritingPiece = Omit<Writing, 'message_id'> & { clear: boolean };

export const MOST_MESSAGE_CHARACTERS = 4000;
