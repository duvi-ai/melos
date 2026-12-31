'use client';

import { useState } from 'react';

import type { ThreadPage } from '@/entities/comment';
import { postPath, topicOf, type Post } from '@/entities/post';
import { useChatAbout } from '@/features/chat';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { coalesce } from '@/shared/lib/coalesce';
import type { SideTab } from '../model/side-tab';
import { useComments } from '../model/use-comments';
import { usePickedWords } from '../model/use-picked-words';
import { PostCard } from './PostCard';
import { PostFrame } from './PostFrame';
import { PostLines } from './PostLines';
import { PostSide } from './PostSide';
import { PostWords } from './PostWords';
import styles from './write.module.css';

export function PostReader({
  organizationId,
  personId,
  today,
  post,
  tab,
  comments: firstComments,
  onChanged,
}: {
  organizationId: string;
  personId: string;
  today: string;
  post: Post;
  tab: SideTab;
  comments: ThreadPage;
  onChanged: (post: Post) => void;
}) {
  const path = postPath(organizationId, post.id);
  useChatAbout(post.id, topicOf(post));
  const comments = useComments(organizationId, post.id, firstComments);
  const pickWords = usePickedWords(post.id, tab, comments);
  const text = post.version?.text ?? '';

  const [reload] = useState(() =>
    coalesce(async () => {
      try {
        onChanged(await apiFetch<Post>(path));
      } catch {
        return;
      }
    }),
  );
  useSignal('post', (id) => {
    if (id === post.id) reload();
  });

  return (
    <>
      <PostFrame head={<h2 className={styles.topic}>{topicOf(post)}</h2>}>
        <PostCard post={post}>
          {!text && post.is_writing ? (
            <PostLines />
          ) : (
            <PostWords
              text={text}
              mark={tab === 'comments' ? comments.markIn(text) : null}
              onPick={pickWords}
            />
          )}
        </PostCard>
        <p className={styles.status}>
          You can read and comment. Select words to comment on them.
        </p>
      </PostFrame>
      <PostSide
        organizationId={organizationId}
        personId={personId}
        post={post}
        text={text}
        today={today}
        tab={tab}
        comments={comments}
        history={null}
        onSelect={comments.select}
      />
    </>
  );
}
