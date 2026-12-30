import { textareaHeight } from '@/shared/ui/field/Textarea';
import { SwitchSkeleton } from '@/shared/ui/field/Switch';
import { SavedField } from '@/shared/ui/form/SavedField';
import {
  SettingAdd,
  SettingRow,
  SettingsCard,
  SettingsControl,
  SettingsGroup,
  SettingsLayout,
} from '@/shared/ui/layout/SettingsSection';
import { Skeleton } from '@/shared/ui/status/Skeleton';
import { SkeletonControl } from '@/shared/ui/status/SkeletonControl';
import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './ProfileSkeleton.module.css';

const still = { saves: 0, error: null };

export function ProfileSkeleton() {
  return (
    <>
      <SiteHeader title="Profile" />
      <PageBody flush layout="settings">
        <SettingsLayout busy>
          <SettingsGroup heading="About you">
            <SettingsCard>
              <SavedField {...still} id="name" label="Name">
                <SkeletonControl />
              </SavedField>
              <SavedField {...still} id="job" label="Job">
                <SkeletonControl />
              </SavedField>
              <SettingRow
                label="Time zone"
                description="Melos plans your days in it"
              >
                <SettingsControl>
                  <SkeletonControl />
                </SettingsControl>
              </SettingRow>
              <SavedField {...still} stacked id="about" label="About">
                <Skeleton
                  height={textareaHeight(2)}
                  radius="var(--radius-control)"
                />
              </SavedField>
              <SettingRow
                label="Write posts for me"
                description={
                  <span className={styles.lines}>
                    <SkeletonText width="15rem" size="small" />
                    <SkeletonText width="6rem" size="small" />
                  </span>
                }
              >
                <SwitchSkeleton />
              </SettingRow>
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup
            heading="How you sound"
            description="Paste things you wrote. Melos learns your voice from them, and only you can see them."
          >
            <SettingsCard>
              <SettingAdd disabled>Add something you wrote</SettingAdd>
              <SavedField
                {...still}
                stacked
                id="words"
                label="Words you never use"
              >
                <SkeletonControl />
              </SavedField>
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup
            heading="What Melos remembers"
            description="Only you can see these. Melos adds to them as you talk."
          >
            <SettingsCard>
              <SettingAdd disabled>Add a note</SettingAdd>
            </SettingsCard>
          </SettingsGroup>
          <SettingsGroup heading="Account">
            <SettingsCard>
              <SettingRow
                label="Sign out"
                description={<SkeletonText width="10rem" size="small" />}
              >
                <SkeletonControl width="4.5rem" size="small" />
              </SettingRow>
            </SettingsCard>
          </SettingsGroup>
        </SettingsLayout>
      </PageBody>
    </>
  );
}
