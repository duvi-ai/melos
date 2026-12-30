'use client';

import { useState } from 'react';

import { PanelButton } from '@/shared/ui/action/PanelButton';
import { Segmented } from '@/shared/ui/action/Segmented';
import { CodeSnippet } from '@/shared/ui/data/CodeSnippet';
import { Modal } from '@/shared/ui/overlay/Modal';
import { AGENTS } from '../model/agents';
import { KeyForm } from './KeyForm';
import styles from './connect.module.css';

const OPTIONS = AGENTS.map(({ id, label }) => ({ value: id, label }));

export function ConnectDialog({
  organizationId,
  mcpUrl,
  onClose,
}: {
  organizationId: string;
  mcpUrl: string;
  onClose: () => void;
}) {
  const [agent, setAgent] = useState(AGENTS[0]);
  const [withKey, setWithKey] = useState(false);
  const [key, setKey] = useState<string | null>(null);

  const usesKey = agent.key && (withKey || !agent.browser);
  const steps = usesKey
    ? key && agent.key?.(mcpUrl, key)
    : agent.browser?.(mcpUrl);

  return (
    <Modal open wide title="Connect a coding agent" onClose={onClose}>
      <Segmented
        label="Coding agent"
        value={agent.id}
        options={OPTIONS}
        onChange={(id) =>
          setAgent(AGENTS.find((other) => other.id === id) ?? agent)
        }
      />
      {steps ? (
        <ol className={styles.steps}>
          {steps.map(({ text, code }) => (
            <li key={text}>
              {text}
              {code && <CodeSnippet code={code} />}
            </li>
          ))}
        </ol>
      ) : (
        <KeyForm
          key={agent.id}
          organizationId={organizationId}
          suggestion={agent.label}
          onCreated={setKey}
        />
      )}
      {usesKey && key && (
        <p className={styles.note} role="status">
          Copy it now. The key is not shown again.
        </p>
      )}
      {agent.browser && agent.key && (
        <div className={styles.other}>
          <PanelButton
            variant="quiet"
            size="small"
            onClick={() => setWithKey(!withKey)}
          >
            {withKey ? 'Sign in with the browser' : 'Use a key instead'}
          </PanelButton>
        </div>
      )}
    </Modal>
  );
}
