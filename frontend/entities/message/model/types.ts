import type { CursorPage } from '@/shared/api/cursor';

export type Action = {
  id: string;
  kind: 'note_added' | 'note_changed' | 'note_forgotten';
  before: { text: string } | null;
  after: { text: string } | null;
};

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
