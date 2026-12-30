import type { CursorPage } from '@/shared/api/cursor';

export type Update = {
  id: string;
  person: { id: string; name: string };
  feature: { id: string; name: string };
  headline: string;
  detail: string;
  created_at: string;
};

export type UpdatePage = CursorPage & { updates: Update[] };
