'use client';

import { useId, useState, type FormEvent } from 'react';

import type { ConnectionCreated, ConnectionItem } from '@/entities/connection';
import { apiFetch } from '@/shared/api/browser';
import { useWrite } from '@/shared/lib/use-write';
import { ActionMenu } from '@/shared/ui/action/ActionMenu';
import { Button } from '@/shared/ui/action/Button';
import { Segmented } from '@/shared/ui/action/Segmented';
import { CodeSnippet } from '@/shared/ui/data/CodeSnippet';
import { DateTime } from '@/shared/ui/data/DateTime';
import { Field } from '@/shared/ui/field/Field';
import { Input } from '@/shared/ui/field/Input';
import { FormError } from '@/shared/ui/form/FormError';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
  SettingsStack,
} from '@/shared/ui/layout/SettingsSection';
import { ConfirmDialog } from '@/shared/ui/overlay/ConfirmDialog';
import { Modal } from '@/shared/ui/overlay/Modal';
import { Callout } from '@/shared/ui/status/Callout';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './ConnectionsView.module.css';

type AgentKind = 'claude-code' | 'claude' | 'codex' | 'cursor' | 'other';

const AGENT_OPTIONS = [
  { value: 'claude-code', label: 'Claude Code' },
  { value: 'claude', label: 'Claude' },
  { value: 'codex', label: 'Codex' },
  { value: 'cursor', label: 'Cursor' },
  { value: 'other', label: 'Another one' },
] as const;

export function ConnectionsView({
  organizationId,
  mcpUrl,
  connections,
}: {
  organizationId: string;
  mcpUrl: string;
  connections: ConnectionItem[];
}) {
  const [connectOpen, setConnectOpen] = useState(false);
  const [agent, setAgent] = useState<AgentKind>('claude-code');
  const [keyName, setKeyName] = useState('');
  const [createdKey, setCreatedKey] = useState<ConnectionCreated | null>(null);
  const [renaming, setRenaming] = useState<ConnectionItem | null>(null);
  const [renameValue, setRenameValue] = useState('');
  const [removing, setRemoving] = useState<ConnectionItem | null>(null);

  const keyNameId = useId();
  const renameId = useId();

  const createWrite = useWrite();
  const renameWrite = useWrite();
  const removeWrite = useWrite();

  function openConnect() {
    createWrite.touch();
    setKeyName('');
    setCreatedKey(null);
    setConnectOpen(true);
  }

  function closeConnect() {
    setConnectOpen(false);
    setCreatedKey(null);
    setKeyName('');
    createWrite.touch();
  }

  async function onCreateKey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = keyName.trim();
    if (!trimmed) {
      createWrite.fail('Give this key a name.');
      return;
    }
    const result = await createWrite.run(
      () =>
        apiFetch<ConnectionCreated>(
          `/organizations/${encodeURIComponent(organizationId)}/connections`,
          {
            method: 'POST',
            body: JSON.stringify({ name: trimmed }),
          },
        ),
      'Unable to create a key. Try again.',
    );
    if (result.ok) {
      setCreatedKey(result.value);
      setKeyName('');
    }
  }

  async function onRename(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!renaming) return;
    const trimmed = renameValue.trim();
    if (!trimmed) {
      renameWrite.fail('Give this connection a name.');
      return;
    }
    const targetId = renaming.id;
    const result = await renameWrite.run(
      () =>
        apiFetch<ConnectionItem>(
          `/organizations/${encodeURIComponent(organizationId)}/connections/${encodeURIComponent(targetId)}`,
          {
            method: 'PATCH',
            body: JSON.stringify({ name: trimmed }),
          },
        ),
      'Unable to rename this connection. Try again.',
    );
    if (result.ok) {
      setRenaming(null);
    }
  }

  async function onRemove() {
    if (!removing) return;
    const targetId = removing.id;
    const result = await removeWrite.run(
      () =>
        apiFetch(
          `/organizations/${encodeURIComponent(organizationId)}/connections/${encodeURIComponent(targetId)}`,
          { method: 'DELETE' },
        ),
      'Unable to remove this connection. Try again.',
    );
    if (result.ok) {
      setRemoving(null);
    }
  }

  function renderAgentSetup() {
    switch (agent) {
      case 'claude-code':
        return (
          <div className={styles.instructions}>
            {createdKey ? (
              <>
                <p className={styles.note}>
                  Run this in your terminal to connect with your new key.
                </p>
                <CodeSnippet
                  code={`claude mcp add --transport http melos ${mcpUrl} --header "Authorization: Bearer ${createdKey.key}"`}
                  label="Copy Claude Code command with key"
                />
              </>
            ) : (
              <>
                <p className={styles.note}>
                  Run this in your terminal, then run /mcp to sign in through
                  your browser.
                </p>
                <CodeSnippet
                  code={`claude mcp add --transport http melos ${mcpUrl}`}
                  label="Copy Claude Code command"
                />
                <p className={styles.note}>
                  Without browser sign-in, create a key below to include{' '}
                  <span className={styles.nowrap}>--header</span>{' '}
                  &quot;Authorization: Bearer melos_...&quot;.
                </p>
              </>
            )}
          </div>
        );
      case 'claude':
        return (
          <div className={styles.instructions}>
            <p className={styles.note}>
              Open Settings, add a custom connector, and enter this address.
              Claude connects from the internet, so Melos needs a public https
              address on port 443.
            </p>
            <CodeSnippet code={mcpUrl} label="Copy Melos MCP address" />
          </div>
        );
      case 'codex':
        return (
          <div className={styles.instructions}>
            <p className={styles.note}>
              Point Codex at this address and sign in with codex mcp login.
            </p>
            <CodeSnippet code={mcpUrl} label="Copy Melos MCP address" />
            <CodeSnippet code="codex mcp login" label="Copy Codex command" />
          </div>
        );
      case 'cursor':
        return (
          <div className={styles.instructions}>
            <p className={styles.note}>
              Cursor does not use Client ID Metadata Documents for browser
              sign-in yet.{' '}
              {createdKey
                ? 'Paste this entry into your mcp.json file.'
                : 'Create a personal key below to generate a ready-to-paste mcp.json entry.'}
            </p>
            <CodeSnippet
              code={
                createdKey
                  ? JSON.stringify(
                      {
                        mcpServers: {
                          melos: {
                            url: mcpUrl,
                            headers: {
                              Authorization: `Bearer ${createdKey.key}`,
                            },
                          },
                        },
                      },
                      null,
                      2,
                    )
                  : mcpUrl
              }
              label={
                createdKey
                  ? 'Copy Cursor mcp.json config'
                  : 'Copy Melos MCP address'
              }
            />
          </div>
        );
      case 'other':
        return (
          <div className={styles.instructions}>
            <p className={styles.note}>
              Add this Streamable HTTP MCP address. It supports OAuth 2.1 with
              Client ID Metadata Documents, or a personal key as Authorization:
              Bearer.
            </p>
            <CodeSnippet code={mcpUrl} label="Copy Melos MCP address" />
            {createdKey && (
              <CodeSnippet
                code={`Authorization: Bearer ${createdKey.key}`}
                label="Copy Authorization header"
              />
            )}
          </div>
        );
    }
  }

  return (
    <>
      <SiteHeader
        title="Connections"
        actions={
          connections.length > 0 ? (
            <Button variant="primary" size="small" onClick={openConnect}>
              Connect a coding agent
            </Button>
          ) : undefined
        }
      />
      <PageBody layout="settings">
        <SettingsLayout>
          <SettingsStack>
            <SettingsGroup
              heading="Connected agents"
              description="Removing a connection stops it right away."
            >
              {connections.length === 0 ? (
                <SettingsCard>
                  <EmptyState
                    compact
                    title="No coding agents connected"
                    description="Connect a coding agent so finished work arrives in Updates."
                    action={
                      <Button variant="primary" onClick={openConnect}>
                        Connect a coding agent
                      </Button>
                    }
                  />
                </SettingsCard>
              ) : (
                <SettingsCard>
                  {connections.map((item) => (
                    <SettingRow
                      key={item.id}
                      label={
                        <span className={styles.rowTitle}>{item.name}</span>
                      }
                      description={
                        <span className={styles.rowMeta}>
                          {item.last_used_at ? (
                            <>
                              Last used{' '}
                              <DateTime value={item.last_used_at} recent />
                            </>
                          ) : (
                            'Never used'
                          )}
                        </span>
                      }
                    >
                      <ActionMenu
                        label={`Actions for ${item.name}`}
                        items={[
                          {
                            label: 'Rename',
                            onSelect: () => {
                              renameWrite.touch();
                              setRenameValue(item.name);
                              setRenaming(item);
                            },
                          },
                          {
                            label: 'Remove',
                            onSelect: () => {
                              removeWrite.touch();
                              setRemoving(item);
                            },
                          },
                        ]}
                      />
                    </SettingRow>
                  ))}
                </SettingsCard>
              )}
            </SettingsGroup>
          </SettingsStack>
        </SettingsLayout>
      </PageBody>

      <Modal
        open={connectOpen}
        wide
        title="Connect a coding agent"
        description="Choose your agent and copy its address or command."
        onClose={closeConnect}
      >
        <div className={styles.modalBody}>
          <div className={styles.agentTabs}>
            <Segmented
              label="Coding agent"
              value={agent}
              options={AGENT_OPTIONS}
              onChange={setAgent}
            />
          </div>

          {renderAgentSetup()}

          <hr className={styles.divider} />

          <section className={styles.keySection} aria-label="Use a key instead">
            <h3 className={styles.keyTitle}>Use a key instead</h3>
            <p className={styles.note}>
              For a server, CI, or an agent without browser sign-in. Each key is
              shown once.
            </p>

            {createdKey ? (
              <div className={styles.instructions}>
                <Callout
                  tone="info"
                  title="Copy this key now. It will not be shown again."
                />
                <CodeSnippet code={createdKey.key} label="Copy personal key" />
                <p className={styles.note}>
                  Use this value in your Authorization: Bearer header.
                </p>
              </div>
            ) : (
              <form className={styles.instructions} onSubmit={onCreateKey}>
                <div className={styles.keyRow}>
                  <Field label="Key name" htmlFor={keyNameId}>
                    <Input
                      id={keyNameId}
                      value={keyName}
                      maxLength={80}
                      placeholder="CI runner"
                      onChange={(event) => {
                        setKeyName(event.target.value);
                        if (createWrite.error) createWrite.touch();
                      }}
                    />
                  </Field>
                  <Button
                    type="submit"
                    variant="secondary"
                    pending={createWrite.pending}
                  >
                    Create key
                  </Button>
                </div>
                {createWrite.error && <FormError message={createWrite.error} />}
              </form>
            )}
          </section>
        </div>
      </Modal>

      <Modal
        open={renaming !== null}
        title="Rename connection"
        onClose={() => {
          if (!renameWrite.pending) setRenaming(null);
        }}
      >
        <form className={styles.modalBody} onSubmit={onRename}>
          <Field label="Name" htmlFor={renameId}>
            <Input
              id={renameId}
              value={renameValue}
              maxLength={80}
              onChange={(event) => {
                setRenameValue(event.target.value);
                if (renameWrite.error) renameWrite.touch();
              }}
            />
          </Field>
          {renameWrite.error && <FormError message={renameWrite.error} />}
          <div className={styles.modalActions}>
            <Button
              variant="secondary"
              disabled={renameWrite.pending}
              onClick={() => setRenaming(null)}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="primary"
              pending={renameWrite.pending}
            >
              Save name
            </Button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={removing !== null}
        title={`Remove ${removing?.name ?? 'connection'}?`}
        description="This coding agent loses access right away."
        confirmLabel="Remove connection"
        pending={removeWrite.pending}
        error={removeWrite.error}
        onConfirm={() => void onRemove()}
        onCancel={() => setRemoving(null)}
      />
    </>
  );
}
