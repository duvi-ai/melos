import type { Role } from '@/entities/session/@x/member';
import type { CursorPage } from '@/shared/api/cursor';

export type Member = {
  user_id: string;
  email: string;
  name: string;
  role: Role;
  team_id: string | null;
  job_title: string;
  agents: string[];
  created_at: string;
};

export type MemberPage = CursorPage & { members: Member[] };
