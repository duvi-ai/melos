export type AgentRequest = {
  client_name: string;
  client_host: string;
  redirect_host: string;
  organizations: { id: string; name: string }[];
};
