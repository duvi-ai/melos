import type { Comment, Person, ReactionKind, Thread } from '@/entities/comment';
import type { Quote } from './quote';

const EARLY = 'early-';

export type EarlyChange = (threads: Thread[]) => Thread[];

export function isEarly({ id }: Comment): boolean {
  return id.startsWith(EARLY);
}

function earlyComment(author: Person, text: string): Comment {
  return {
    id: `${EARLY}${Date.now()}`,
    author,
    made_by: 'person',
    text,
    request_state: null,
    change: null,
    reactions: [],
    edited_at: null,
    created_at: new Date().toISOString(),
  };
}

export function earlyThread(
  author: Person,
  text: string,
  quote: Quote | null,
): Thread {
  return {
    ...earlyComment(author, text),
    quote: quote?.text ?? null,
    quote_start: quote?.start ?? null,
    version_number: null,
    done_at: null,
    replies: [],
  };
}

export function withReply(
  threadId: string,
  author: Person,
  text: string,
): EarlyChange {
  const reply = earlyComment(author, text);
  return (threads) =>
    threads.map((thread) =>
      thread.id === threadId
        ? { ...thread, replies: [...thread.replies, reply] }
        : thread,
    );
}

export function withReaction(
  commentId: string,
  kind: ReactionKind,
  person: Person,
  reacted: boolean,
): EarlyChange {
  function change<One extends Comment>(comment: One): One {
    if (comment.id !== commentId) return comment;
    const others = comment.reactions.filter((one) => one.kind !== kind);
    const people = (
      comment.reactions.find((one) => one.kind === kind)?.people ?? []
    ).filter(({ id }) => id !== person.id);
    if (!reacted) people.push(person);
    return {
      ...comment,
      reactions: people.length > 0 ? [...others, { kind, people }] : others,
    };
  }
  return (threads) =>
    threads.map((thread) => ({
      ...change(thread),
      replies: thread.replies.map(change),
    }));
}
