import type { CursorPage } from '@/shared/api/cursor';

export type BellEntry = {
  id: string;
  thread_id: string | null;
  author: { id: string; name: string } | null;
  text: string;
  is_reply: boolean;
  is_question: boolean;
  created_at: string;
  post: { id: string; topic: string; is_own: boolean };
};

export type BellPage = CursorPage & {
  entries: BellEntry[];
  opened_at: string | null;
};
