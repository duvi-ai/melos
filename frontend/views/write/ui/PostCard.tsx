import type { ReactNode } from 'react';

import type { Post } from '@/entities/post';
import { longDayLabel } from '@/shared/lib/date-range';
import { Avatar } from '@/shared/ui/data/Avatar';
import styles from './write.module.css';

export function PostCard({
  post,
  children,
}: {
  post: Post;
  children: ReactNode;
}) {
  return (
    <article className={styles.card}>
      <header className={styles.author}>
        <Avatar id={post.person.id} name={post.person.name} />
        <p>
          <strong>{post.person.name}</strong>
          {post.day && (
            <time dateTime={post.day}>{longDayLabel(post.day)}</time>
          )}
        </p>
      </header>
      {children}
    </article>
  );
}
