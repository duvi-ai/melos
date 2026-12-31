'use client';

import { useRef, useState } from 'react';

import { postHref, PostStatus, topicOf, type PostRow } from '@/entities/post';
import { apiFetch } from '@/shared/api/browser';
import { shortDayLabel } from '@/shared/lib/date-range';
import { useWrite } from '@/shared/lib/use-write';
import { RowMenu } from '@/shared/ui/action/RowMenu';
import { Avatar } from '@/shared/ui/data/Avatar';
import { Row } from '@/shared/ui/data/Row';
import { DayPicker } from '@/shared/ui/field/DayPicker';
import { FormError } from '@/shared/ui/form/FormError';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { MOST_TOPIC } from '../model/limits';
import styles from './launches.module.css';
import { WordsDialog } from './WordsDialog';

export function PartRow({
  path,
  post,
  own,
  manages,
  today,
  launchDay,
}: {
  path: string;
  post: PostRow;
  own: boolean;
  manages: boolean;
  today: string;
  launchDay: string;
}) {
  const [changing, setChanging] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
  const { error, run } = useWrite();
  const { name } = post.person;
  const min = launchDay > today ? launchDay : today;

  function change(changes: { topic: string } | { day: string }) {
    return apiFetch(path, { method: 'PATCH', body: JSON.stringify(changes) });
  }

  return (
    <>
      <Row
        href={postHref(post.id, own)}
        mark={<Avatar id={post.person.id} name={name} />}
        name={<span className={styles.whole}>{topicOf(post)}</span>}
        detail={
          <span className={styles.whole}>
            <PostStatus post={post} author={own ? 'You' : name} />
          </span>
        }
      >
        {post.day && (
          <time className={styles.day} dateTime={post.day}>
            {shortDayLabel(post.day, today)}
          </time>
        )}
        {manages && (
          <div className={styles.menu}>
            {post.state !== 'posted' && (
              <RowMenu
                label={
                  own
                    ? 'Options for your part'
                    : `Options for the part of ${name}`
                }
                items={[
                  {
                    label: 'Change this part',
                    onSelect: () => setChanging(true),
                  },
                  {
                    label: 'Move to another day',
                    onSelect: () => picker.current?.showPicker(),
                  },
                  {
                    label: 'Leave out',
                    title: own ? 'Leave yourself out?' : `Leave ${name} out?`,
                    description:
                      'A post its author edited stays with them. Otherwise it is deleted.',
                    confirmLabel: 'Leave out',
                    failure: 'Unable to leave them out. Try again.',
                    action: () => apiFetch(path, { method: 'DELETE' }),
                  },
                ]}
              />
            )}
            <DayPicker
              ref={picker}
              value={post.day}
              min={min}
              onPick={(day) =>
                void run(
                  () => change({ day }),
                  'Unable to move this post. Try again.',
                )
              }
            />
          </div>
        )}
      </Row>
      {error && <FormError message={error} />}
      <OverlayPresence>
        {changing && (
          <WordsDialog
            title="Change this part"
            description="Melos writes the post again, unless its author edited it."
            label={own ? 'What you tell' : `What ${name} tells`}
            value={post.topic}
            most={MOST_TOPIC}
            failure="Unable to change this part. Try again."
            save={(topic) => change({ topic })}
            onClose={() => setChanging(false)}
          />
        )}
      </OverlayPresence>
    </>
  );
}
