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
import { PostSide } from './PostSide';
import { PostWords } from './PostWords';
import styles from './write.module.css';

export function PostReader({
  organizationId,
  personId,
  today,
  first,
  tab,
  comments: firstComments,
}: {
  organizationId: string;
  personId: string;
  today: string;
  first: Post;
  tab: SideTab;
  comments: ThreadPage;
}) {
  const path = postPath(organizationId, first.id);
  const [given, setGiven] = useState(first);
  const [post, setPost] = useState(first);
  useChatAbout(first.id, topicOf(post));
  const comments = useComments(organizationId, first.id, firstComments);
  const pickWords = usePickedWords(first.id, tab, comments);
  const text = post.version?.text ?? '';
  if (first !== given) {
    setGiven(first);
    setPost(first);
  }

  const [reload] = useState(() =>
    coalesce(async () => {
      try {
        setPost(await apiFetch<Post>(path));
      } catch {
        return;
      }
    }),
  );
  useSignal('post', (id) => {
    if (id === first.id) reload();
  });

  return (
    <>
      <div className={styles.main}>
        <div className={styles.post}>
          <h2 className={styles.topic}>{topicOf(post)}</h2>
          <PostCard post={post}>
            <PostWords
              text={text}
              mark={tab === 'comments' ? comments.markIn(text) : null}
              onPick={pickWords}
            />
          </PostCard>
          <p className={styles.status}>
            You can read and comment. Select words to comment on them.
          </p>
        </div>
      </div>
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
