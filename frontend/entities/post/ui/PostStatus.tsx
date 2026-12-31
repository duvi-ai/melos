import { POST_STATE_LABELS, type PostRow } from '../model/types';
import styles from './PostStatus.module.css';

export function PostStatus({
  post,
  author = null,
}: {
  post: PostRow;
  author?: string | null;
}) {
  return (
    <span
      className={styles.status}
      data-state={post.is_writing ? 'writing' : post.state}
    >
      {author && `${author}, `}
      {post.is_writing ? 'Being written' : POST_STATE_LABELS[post.state]}
    </span>
  );
}
