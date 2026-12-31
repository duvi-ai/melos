import type { CursorPage } from '@/shared/api/cursor';

export type Update = {
  id: string;
  person: { id: string; name: string };
  feature: { id: string; name: string };
  headline: string;
  detail: string;
  created_at: string;
  posts: { id: string; topic: string }[];
};

export type CloseUpdate = {
  update: Update;
  score: number;
  linked: string[];
  further: Update[];
};

export type UpdateMap = { update: Update; close: CloseUpdate[] };

export type UpdatePage = CursorPage & { updates: Update[] };
