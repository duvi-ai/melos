import type { Launch } from '@/entities/launch';
import { shortDayLabel } from '@/shared/lib/date-range';
import { counted } from '@/shared/lib/format';
import { Avatar } from '@/shared/ui/data/Avatar';
import { Row } from '@/shared/ui/data/Row';
import styles from './launches.module.css';

function stateOf(
  { is_planning, has_failed, retry_at, day, posts }: Launch,
  today: string,
): string {
  if (posts.length === 0) {
    if (retry_at) return 'The model isn’t answering';
    if (is_planning) return 'Melos is planning the posts';
    return has_failed ? 'The posts aren’t planned' : 'Nobody has a part yet';
  }
  const posted = posts.filter(({ state }) => state === 'posted').length;
  if (day < today) return `${posted} of ${posts.length} posted`;
  const ready = posts.filter(({ state }) => state === 'ready').length + posted;
  return ready === 0
    ? 'Not written yet'
    : `${ready} of ${counted(posts.length, 'post', 'posts')} ready`;
}

export function LaunchRow({
  launch,
  today,
}: {
  launch: Launch;
  today: string;
}) {
  const people = new Map(
    launch.posts.map(({ person }) => [person.id, person.name]),
  );

  return (
    <Row
      href={`/launches/${launch.id}`}
      name={launch.name}
      detail={stateOf(launch, today)}
    >
      <span className={styles.people}>
        {[...people].map(([id, name]) => (
          <Avatar key={id} id={id} name={name} size="small" />
        ))}
      </span>
      <time className={styles.day} dateTime={launch.day}>
        {shortDayLabel(launch.day, today)}
      </time>
    </Row>
  );
}
