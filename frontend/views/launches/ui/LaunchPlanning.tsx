import { launchPath, type Launch } from '@/entities/launch';
import { apiFetch } from '@/shared/api/browser';
import { clockLabel, parseTimestamp, zonedTime } from '@/shared/lib/calendar';
import { counted, joinWords } from '@/shared/lib/format';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { useWrite } from '@/shared/lib/use-write';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { MelosFace } from '@/shared/ui/brand/MelosFace';
import { FormError } from '@/shared/ui/form/FormError';
import { SettingRow } from '@/shared/ui/layout/SettingsSection';
import { Dots } from '@/shared/ui/status/Dots';
import styles from './launches.module.css';

const MOST_NAMES = 4;

function nameAll(people: Launch['considered']): string {
  const names = people.map(({ name }) => name);
  if (names.length <= MOST_NAMES) return joinWords(names);
  const shown = names.slice(0, MOST_NAMES - 1);
  const others = counted(names.length - shown.length, 'other', 'others');
  return joinWords([...shown, others]);
}

export function LaunchPlanning({
  organizationId,
  manages,
  launch,
}: {
  organizationId: string;
  manages: boolean;
  launch: Launch;
}) {
  const zone = useDisplayTimeZone();
  const { pending, error, run } = useWrite();
  const { considered, has_failed: failed, retry_at: retryAt } = launch;
  const stuck = failed || retryAt !== null;

  const [label, description] = failed
    ? [
        'Melos couldn’t plan the posts',
        'The model didn’t give an answer that can be used.',
      ]
    : retryAt
      ? [
          'The model isn’t answering',
          `Melos tries again at ${clockLabel(zonedTime(parseTimestamp(retryAt), zone))}`,
        ]
      : considered.length > 0
        ? [
            'Deciding who tells what',
            `From the updates of ${nameAll(considered)}`,
          ]
        : [
            'Reading your team’s updates',
            'Looking for work that belongs to this launch',
          ];

  return (
    <>
      <SettingRow
        mark={<MelosFace mood={stuck ? 'stuck' : 'busy'} />}
        label={
          <span className={styles.doing} role="status">
            {label}
            {!stuck && <Dots />}
          </span>
        }
        description={description}
      >
        {stuck && manages && (
          <PanelButton
            size="small"
            pending={pending}
            onClick={() =>
              void run(
                () =>
                  apiFetch(`${launchPath(organizationId, launch.id)}/plan`, {
                    method: 'POST',
                  }),
                'Unable to start again. Try once more.',
              )
            }
          >
            {failed ? 'Try again' : 'Try now'}
          </PanelButton>
        )}
      </SettingRow>
      {error && <FormError message={error} />}
    </>
  );
}
