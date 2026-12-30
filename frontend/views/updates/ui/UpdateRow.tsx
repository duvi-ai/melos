import Link from 'next/link';

import type { Update } from '@/entities/update';
import { isPlainClick } from '@/shared/lib/plain-click';
import { Avatar } from '@/shared/ui/data/Avatar';
import { DateTime } from '@/shared/ui/data/DateTime';
import styles from './updates.module.css';

export function UpdateRow({
  update,
  own,
  dated,
  href,
  onOpen,
}: {
  update: Update;
  own: boolean;
  dated: boolean;
  href: string;
  onOpen: () => void;
}) {
  return (
    <Link
      className={styles.row}
      href={href}
      prefetch={false}
      onClick={(event) => {
        if (!isPlainClick(event)) return;
        event.preventDefault();
        onOpen();
      }}
    >
      <Avatar id={update.person.id} name={update.person.name} />
      <span className={styles.main}>
        <span className={styles.meta}>
          <span className={styles.person}>
            {own ? 'You' : update.person.name}
          </span>
          <span>
            {update.feature.name},{' '}
            <DateTime value={update.created_at} recent={dated} clock={!dated} />
          </span>
        </span>
        <span className={styles.headline}>{update.headline}</span>
      </span>
    </Link>
  );
}
