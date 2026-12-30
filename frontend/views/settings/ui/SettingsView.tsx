import {
  isAdminRole,
  ROLE_DESCRIPTIONS,
  ROLE_LABELS,
  type Organization,
} from '@/entities/session';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { Callout } from '@/shared/ui/status/Callout';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { DeleteOrganization } from './DeleteOrganization';
import { LeaveOrganization } from './LeaveOrganization';
import { RenameOrganization } from './RenameOrganization';
import { WritingGroup } from './WritingGroup';
import { OrganizationTimeZone } from './OrganizationTimeZone';

export function SettingsView({
  organization,
  personId,
  timeZones,
}: {
  organization: Organization;
  personId: string;
  timeZones: string[];
}) {
  const manages = isAdminRole(organization.role);

  return (
    <>
      <SiteHeader title="Settings" />
      <PageBody flush layout="settings">
        <SettingsLayout>
          {organization.problems.includes('REEMBED_NEEDED') && (
            <Callout
              tone="warning"
              title="Search only finds exact words"
              detail="EMBEDDING_MODEL was changed. On the server, run python -m app.cli reembed."
            />
          )}
          {organization.problems.includes('EMBEDDING_FAILING') && (
            <Callout
              tone="warning"
              title="Search only finds new updates by exact words"
              detail="The search model isn't answering. On the server, run python -m app.cli jobs to see why."
            />
          )}
          {organization.problems.includes('MODEL_BLOCKED') && (
            <Callout
              tone="warning"
              title="The agent can't use its model"
              detail="On the server, run python -m app.cli check-model to see why."
            />
          )}
          <SettingsGroup heading="General">
            <SettingsCard>
              <SettingRow label="Name" description={organization.name}>
                {manages && <RenameOrganization organization={organization} />}
              </SettingRow>
              <OrganizationTimeZone
                organization={organization}
                timeZones={timeZones}
                editable={manages}
              />
              <SettingRow
                label="Your role"
                description={ROLE_DESCRIPTIONS[organization.role]}
              >
                {ROLE_LABELS[organization.role]}
              </SettingRow>
            </SettingsCard>
          </SettingsGroup>
          <WritingGroup organization={organization} editable={manages} />
          <SettingsGroup heading="Leave">
            <SettingsCard>
              <SettingRow
                label={`Leave ${organization.name}`}
                description="Your posts and updates stay here. Your notes and samples are deleted."
              >
                <LeaveOrganization
                  organization={organization}
                  personId={personId}
                />
              </SettingRow>
              {organization.role === 'owner' && (
                <SettingRow
                  label="Delete organization"
                  description="Every post, update and launch goes, for everyone"
                >
                  <DeleteOrganization organization={organization} />
                </SettingRow>
              )}
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
