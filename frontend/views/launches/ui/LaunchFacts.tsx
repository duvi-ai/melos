import type { Launch } from '@/entities/launch';
import { longDayLabel } from '@/shared/lib/date-range';
import { DayButton } from '@/shared/ui/field/DayButton';
import { FormError } from '@/shared/ui/form/FormError';
import { SavedTextarea } from '@/shared/ui/form/SavedText';
import {
  SettingRow,
  SettingsCard,
  SettingsGroup,
} from '@/shared/ui/layout/SettingsSection';
import { FACTS_HINT, MOST_FACTS } from '../model/limits';

const FACTS_LABEL = 'What’s true about it';

export function LaunchFacts({
  launch,
  editable,
  today,
  error,
  onMove,
  save,
}: {
  launch: Launch;
  editable: boolean;
  today: string;
  error: string | null;
  onMove: (day: string) => void;
  save: (facts: string) => Promise<unknown>;
}) {
  return (
    <SettingsGroup heading="The launch">
      <SettingsCard>
        <SettingRow
          label="Day"
          description={
            editable ? (
              <DayButton value={launch.day} min={today} onPick={onMove} />
            ) : (
              longDayLabel(launch.day)
            )
          }
        />
        {error && <FormError message={error} />}
        {editable ? (
          <SavedTextarea
            label={FACTS_LABEL}
            description={FACTS_HINT}
            placeholder="What it does, for whom, and what it costs"
            missing="Say what is true about it"
            most={MOST_FACTS}
            value={launch.facts}
            save={save}
          />
        ) : (
          <SettingRow label={FACTS_LABEL} description={launch.facts} />
        )}
      </SettingsCard>
    </SettingsGroup>
  );
}
