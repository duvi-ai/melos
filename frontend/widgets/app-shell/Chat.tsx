'use client';

import {
  MOST_MESSAGE_CHARACTERS,
  type Action,
  type Message,
} from '@/entities/message';
import {
  ActionCard,
  ChatPanel,
  ChatTurn,
  Composer,
  FailedReply,
} from '@/features/chat';
import { byDay } from '@/shared/lib/by-day';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { DayDivider } from '@/shared/ui/data/DayDivider';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { ThreadScroll } from '@/shared/ui/layout/ThreadScroll';
import styles from './Chat.module.css';
import { useMessages } from './messages-context';

const DID: Record<Action['kind'], string> = {
  note_added: 'Kept a note',
  note_changed: 'Changed a note',
  note_forgotten: 'Forgot a note',
};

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

  const turns = byDay(chat.items, zone)
    .reverse()
    .flatMap(({ day, at, items }) => [
      <DayDivider key={day} at={at} />,
      ...items.reverse().map(({ id, role, text, actions, failed }) =>
        role === 'person' ? (
          <ChatTurn key={id} role="user" content={text}>
            {failed && (
              <FailedReply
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
          >
            {actions.map(({ id: actionId, kind, before, after }) => (
              <ActionCard
                key={actionId}
                title={DID[kind]}
                text={(after ?? before)?.text ?? ''}
                href="/profile"
              />
            ))}
          </ChatTurn>
        ),
      ),
    ]);

  if (answering)
    turns.push(
      <ChatTurn
        key={replyKey(answering)}
        role="agent"
        content={chat.writing?.text ?? ''}
        doing={chat.writing?.doing}
        writing
      />,
    );
  if (chat.sending)
    turns.push(<ChatTurn key="sending" role="user" content={chat.sending} />);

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
        {answering ? 'Melos is writing' : chat.heard?.text}
      </span>
    </>
  );
}

export function Chat() {
  const { about, sendError, retryError, send } = useMessages();

  return (
    <ChatPanel
      thread={<Thread />}
      composer={
        <Composer
          about={about?.topic ?? null}
          most={MOST_MESSAGE_CHARACTERS}
          error={sendError ?? retryError}
          onSend={send}
        />
      }
    />
  );
}
