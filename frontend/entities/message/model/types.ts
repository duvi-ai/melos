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

export type PostPlanned = ActionBase & {
  kind: 'post_planned';
  before: null;
  after: { topic: string; day: string; reason: string };
};

export type PostMoved = ActionBase & {
  kind: 'post_moved';
  before: { topic: string; day: string | null; reason: string };
  after: { day: string; reason: string };
};

export type LaunchAdded = ActionBase & {
  kind: 'launch_added';
  before: null;
  after: { name: string; day: string };
};

export type Changed = ActionBase & {
  kind: 'changed';
  before: { fields: Record<string, unknown> } | null;
  after: {
    page:
      | 'post'
      | 'profile'
      | 'settings'
      | 'people'
      | 'launch'
      | 'launches'
      | 'updates';
    title: string;
    text: string;
  };
};

export type PostAction = PostWritten | PostChanged | PostPlanned | PostMoved;

export type Action = NoteAction | PostAction | LaunchAdded | Changed;

export type Message = {
  id: string;
  role: 'person' | 'agent';
  text: string;
  reply_id: string | null;
  failed: boolean;
  actions: Action[];
  sources: { url: string; title: string }[];
  suggestions: string[];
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
  thinking: { kind: 'thought' | 'step'; text: string }[];
  seconds: number;
};

export type WritingPiece = Omit<Writing, 'message_id' | 'thinking'> & {
  clear: boolean;
  thought: string;
};

export const MOST_MESSAGE_CHARACTERS = 4000;
