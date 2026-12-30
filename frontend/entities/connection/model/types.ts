export type Connection = {
  id: string;
  name: string;
  last_used_at: string | null;
  created_at: string;
};

export type CreatedConnection = Connection & { key: string };
