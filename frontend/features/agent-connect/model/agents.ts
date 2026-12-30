type Step = { text: string; code?: string };

type Agent = {
  id: string;
  label: string;
  browser?: (url: string) => Step[];
  key?: (url: string, key: string) => Step[];
};

const SEND_BY_ITSELF: Step = {
  text: 'Add this line to ~/.codex/AGENTS.md, so Codex sends updates by itself',
  code: 'When you finish a fix, a feature or a decision, send one short update with the melos send_update tool before your last message.',
};

export const AGENTS: readonly Agent[] = [
  {
    id: 'claude-code',
    label: 'Claude Code',
    browser: (url) => [
      {
        text: 'Run this in your terminal',
        code: `claude mcp add --transport http melos ${url}`,
      },
      { text: 'Open Claude Code, type /mcp, choose melos and sign in' },
    ],
    key: (url, key) => [
      {
        text: 'Run this in your terminal',
        code: `claude mcp add --transport http melos ${url} --header "Authorization: Bearer ${key}"`,
      },
    ],
  },
  {
    id: 'claude',
    label: 'Claude',
    browser: (url) => [
      {
        text: 'In Settings, open Connectors and add a custom connector with this address',
        code: url,
      },
      {
        text: 'Press Connect and sign in. Claude connects from the internet, so this address must be public',
      },
    ],
  },
  {
    id: 'codex',
    label: 'Codex',
    browser: (url) => [
      {
        text: 'Run this in your terminal',
        code: `codex mcp add melos --url ${url}`,
      },
      { text: 'Sign in in the browser that opens' },
      SEND_BY_ITSELF,
    ],
    key: (url, key) => [
      {
        text: 'Keep the key where Codex runs',
        code: `export MELOS_KEY=${key}`,
      },
      {
        text: 'Run this in the same terminal',
        code: `codex mcp add melos --url ${url} --bearer-token-env-var MELOS_KEY`,
      },
      SEND_BY_ITSELF,
    ],
  },
  {
    id: 'cursor',
    label: 'Cursor',
    key: (url, key) => [
      {
        text: 'Add this to ~/.cursor/mcp.json',
        code: JSON.stringify(
          {
            mcpServers: {
              melos: { url, headers: { Authorization: `Bearer ${key}` } },
            },
          },
          null,
          2,
        ),
      },
    ],
  },
  {
    id: 'other',
    label: 'Another one',
    browser: (url) => [
      { text: 'Add this address as a remote MCP server', code: url },
      { text: 'Sign in when it asks' },
    ],
    key: (url, key) => [
      { text: 'Add this address as a remote MCP server', code: url },
      {
        text: 'Send this header with every request',
        code: `Authorization: Bearer ${key}`,
      },
    ],
  },
];
