export type ConnectionItem = {
  id: string;
  name: string;
  last_used_at: string | null;
  created_at: string;
};

export type ConnectionCreated = ConnectionItem & {
  key: string;
};

export type ConnectionList = {
  connections: ConnectionItem[];
};
