import type { CursorPage } from '@/shared/api/cursor';

export type PostState = 'planned' | 'question' | 'ready' | 'posted';

export type PostRow = {
  id: string;
  person: { id: string; name: string };
  feature: { id: string; name: string } | null;
  topic: string;
  day: string | null;
  state: PostState;
  is_writing: boolean;
  comment_count: number;
  posted_at: string | null;
  created_at: string;
};

export type PostPage = CursorPage & { posts: PostRow[] };

export type PostVersion = {
  id: string;
  number: number;
  text: string;
  updated_at: string;
};

export type Post = PostRow & {
  angle: string;
  day_reason: string;
  question: string | null;
  version: PostVersion | null;
  updates: { id: string; headline: string }[];
  deleted_at: string | null;
};

type HistoryEntryBase = { id: string; created_at: string };

export type PostSave = HistoryEntryBase & {
  kind: 'version';
  version_number: number;
  text: string;
  made_by: 'person' | 'melos';
  request: string | null;
  based_on: number | null;
  is_restored: boolean;
};

export type PostEvent = HistoryEntryBase & {
  kind:
    | 'planned'
    | 'moved'
    | 'copied'
    | 'posted'
    | 'not_posted'
    | 'deleted'
    | 'recovered'
    | 'comment_done';
  person: { id: string; name: string } | null;
  from_day: string | null;
  to_day: string | null;
};

export type HistoryEntry = PostSave | PostEvent;

export type HistoryPage = CursorPage & { history: HistoryEntry[] };

export const POST_STATE_LABELS: Record<PostState, string> = {
  planned: 'Not written yet',
  question: 'Needs an answer',
  ready: 'Ready',
  posted: 'Posted',
};

export const MOST_POST_CHARACTERS = 3000;
export const MOST_ANSWER_CHARACTERS = 280;
