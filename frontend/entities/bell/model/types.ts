import type { CursorPage } from '@/shared/api/cursor';

export type BellEntry = {
  id: string;
  thread_id: string;
  author: { id: string; name: string };
  text: string;
  is_reply: boolean;
  created_at: string;
  post: { id: string; topic: string; is_own: boolean };
};

export type BellPage = CursorPage & {
  entries: BellEntry[];
  opened_at: string | null;
};
