import type { PostRow } from '@/entities/post/@x/launch';
import type { CursorPage } from '@/shared/api/cursor';

export type Launch = {
  id: string;
  name: string;
  day: string;
  facts: string;
  is_planning: boolean;
  has_failed: boolean;
  retry_at: string | null;
  considered: { id: string; name: string }[];
  posts: PostRow[];
};

export type LaunchPage = CursorPage & { launches: Launch[] };
