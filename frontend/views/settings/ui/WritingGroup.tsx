'use client';

import type { Organization } from '@/entities/session';
import { apiFetch } from '@/shared/api/browser';
import { SavedTextarea } from '@/shared/ui/form/SavedText';
import { SavedWords } from '@/shared/ui/form/SavedWords';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
} from '@/shared/ui/layout/SettingsSection';

const PRIVATE_WORDS = 'Customers, secret projects. No post can have them.';

export function WritingGroup({
  organization,
  editable,
}: {
  organization: Organization;
  editable: boolean;
}) {
  const { id, writing_rules, private_words } = organization;

  function save(changes: Partial<Organization>) {
    return apiFetch(`/organizations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(changes),
      keepalive: true,
    });
  }

  return (
    <SettingsGroup heading="Writing" description="For everyone's posts.">
      <SettingsCard>
        {editable ? (
          <>
            <SavedTextarea
              label="Rules"
              placeholder="How you talk about your work, and what stays out"
              most={2000}
              value={writing_rules}
              save={(rules) => save({ writing_rules: rules })}
            />
            <SavedWords
              label="Private words"
              description={PRIVATE_WORDS}
              value={private_words}
              save={(words) => save({ private_words: words })}
            />
          </>
        ) : (
          <>
            <SettingRow
              label="Rules"
              description={writing_rules || 'None yet'}
            />
            <SettingRow
              label="Private words"
              description={private_words.join(', ') || 'None yet'}
            />
          </>
        )}
      </SettingsCard>
    </SettingsGroup>
  );
}
