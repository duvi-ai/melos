'use client';

import {
  MOST_MESSAGE_CHARACTERS,
  type Action,
  type Message,
} from '@/entities/message';
import {
  ChatPanel,
  ChatTurn,
  Composer,
  FailedTurn,
  TurnSources,
  TurnTools,
} from '@/features/chat';
import { byDay } from '@/shared/lib/by-day';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { DayDivider } from '@/shared/ui/data/DayDivider';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { ThreadScroll } from '@/shared/ui/layout/ThreadScroll';
import styles from './Chat.module.css';
import { DoneCard } from './DoneCard';
import { useMessages } from './messages-context';

function canUndo({ kind, before, after, undone_at }: Action): boolean {
  if (undone_at) return false;
  if (kind === 'post_planned' || kind === 'post_moved') return true;
  if (kind === 'changed') return before !== null;
  return (
    (kind === 'post_written' || kind === 'post_changed') &&
    Boolean(before.version_id && after?.version_id)
  );
}

function replyKeys(items: Message[]): Map<string, string> {
  const keys = new Map<string, string>();
  for (const { id, reply_id } of items) if (reply_id) keys.set(reply_id, id);
  return keys;
}

function Thread() {
  const chat = useMessages();
  const zone = useDisplayTimeZone();
  const keys = replyKeys(chat.items);
  const replyKey = (id: string) => `reply-${id}`;
  const answering = chat.writing?.message_id ?? chat.waitsFor?.id;
  const isWaiting =
    Boolean(answering) || chat.sends.some(({ failed }) => !failed);

  function undoIn(messageId: string, actions: Action[]) {
    const last = actions.findLast(canUndo);
    return last ? () => void chat.undo(messageId, last.id) : null;
  }

  const turns = byDay(chat.items, zone)
    .reverse()
    .flatMap(({ day, at, items }) => [
      <DayDivider key={day} at={at} />,
      ...items.reverse().map(({ id, role, text, failed, ...message }) =>
        role === 'person' ? (
          <ChatTurn key={id} role="user" content={text}>
            {failed && (
              <FailedTurn
                text="Unable to reply."
                pending={chat.retrying}
                onRetry={() => void chat.retry(id)}
              />
            )}
          </ChatTurn>
        ) : (
          <ChatTurn
            key={replyKey(keys.get(id) ?? id)}
            role="agent"
            content={text}
            thinking={chat.written[keys.get(id) ?? '']?.thinking}
            seconds={chat.written[keys.get(id) ?? '']?.seconds}
          >
            {message.actions.map((action) => (
              <DoneCard key={action.id} action={action} />
            ))}
            <TurnSources
              sources={message.sources}
              suggestions={message.suggestions}
            />
            <TurnTools
              text={text}
              pending={chat.undoing}
              error={chat.undoFailed?.id === id ? chat.undoFailed.text : null}
              onUndo={undoIn(id, message.actions)}
            />
          </ChatTurn>
        ),
      ),
    ]);

  for (const { key, text, failed } of chat.sends)
    turns.push(
      <ChatTurn key={`send-${key}`} role="user" content={text}>
        {failed && (
          <FailedTurn text="Not sent." onRetry={() => chat.sendAgain(key)} />
        )}
      </ChatTurn>,
    );
  if (isWaiting)
    turns.push(
      <ChatTurn
        key={answering ? replyKey(answering) : 'waiting'}
        role="agent"
        content={chat.writing?.text ?? ''}
        doing={chat.writing?.doing}
        thinking={chat.writing?.thinking}
        seconds={chat.writing?.seconds}
        writing
      />,
    );

  return (
    <>
      <ThreadScroll
        className={styles.scroll}
        label="older messages"
        more={chat.more}
        pending={chat.pending}
        error={chat.error}
        onMore={() => void chat.loadMore()}
        jump={chat.sentCount}
      >
        <div className={styles.turns}>
          {turns.length > 0 ? (
            turns
          ) : (
            <EmptyState
              compact
              title="Tell Melos what happened"
              description="Ask what people finished, or ask for words for a post. Only you can read this chat."
            />
          )}
        </div>
      </ThreadScroll>
      <span className={styles.heard} role="status">
        {isWaiting ? 'Melos is writing' : chat.heard?.text}
      </span>
    </>
  );
}

export function Chat() {
  const { about, retryError, send } = useMessages();

  return (
    <ChatPanel
      thread={<Thread />}
      composer={
        <Composer
          about={about?.topic ?? null}
          most={MOST_MESSAGE_CHARACTERS}
          error={retryError}
          onSend={send}
        />
      }
    />
  );
}
