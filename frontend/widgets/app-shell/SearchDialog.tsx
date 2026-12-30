'use client';

import { Search } from 'lucide-react';
import { useRouter } from 'next/navigation';
import {
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
} from 'react';

import { SEARCH_MAX } from '@/shared/lib/search-text';
import { useModifierKey } from '@/shared/lib/use-modifier-key';
import { useDialog } from '@/shared/ui/overlay/use-dialog';
import { readRecent, remember } from './recent-searches';
import {
  iconOf,
  matchRange,
  pageItems,
  type SearchGroup,
  type SearchItem,
} from './search-items';
import styles from './SearchDialog.module.css';
import { useSearchResults } from './use-search-results';

function Label({ label, text }: { label: string; text: string }) {
  const range = matchRange(label, text);
  if (!range) return <span className={styles.label}>{label}</span>;
  const [start, end] = range;

  return (
    <span className={styles.label}>
      {label.slice(0, start)}
      <mark className={styles.match}>{label.slice(start, end)}</mark>
      {label.slice(end)}
    </span>
  );
}

export function SearchDialog({
  organizationId,
  personId,
  onClose,
}: {
  organizationId: string;
  personId: string;
  onClose: () => void;
}) {
  const router = useRouter();
  const dialog = useDialog(true);
  const input = useRef<HTMLInputElement>(null);
  const pressedOutside = useRef(false);
  const listId = useId();
  const modifier = useModifierKey();
  const [text, setText] = useState('');
  const [active, setActive] = useState(0);
  const [recent] = useState(() => readRecent(organizationId, personId));
  const { groups, pending, failed } = useSearchResults(
    organizationId,
    personId,
    text,
  );
  const searching = text.trim().length > 0;
  const recentIds = new Set(recent.map(({ id }) => id));

  const shown: SearchGroup[] = [
    { label: 'Recent', items: searching ? [] : recent },
    {
      label: 'Go to',
      items: pageItems(text).filter(
        ({ id }) => searching || !recentIds.has(id),
      ),
    },
    ...groups,
  ].filter(({ items }) => items.length > 0);
  const options = shown.flatMap(({ items }) => items);
  const selected = Math.min(active, options.length - 1);
  const optionId = (index: number) => `${listId}-${index}`;
  const activeId = selected >= 0 ? optionId(selected) : undefined;

  useLayoutEffect(() => {
    input.current?.focus();
  }, []);

  useEffect(() => {
    if (activeId)
      document.getElementById(activeId)?.scrollIntoView({ block: 'nearest' });
  }, [activeId]);

  function open(item: SearchItem, newTab: boolean) {
    if (item.kind !== 'all') remember(organizationId, personId, item);
    onClose();
    if (newTab) window.open(item.href, '_blank', 'noopener');
    else router.push(item.href);
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.nativeEvent.isComposing) return;
    const modified = event.metaKey || event.ctrlKey;
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];

    if (step) {
      event.preventDefault();
      if (options.length > 0)
        setActive((selected + step + options.length) % options.length);
    } else if (event.key === 'Enter') {
      event.preventDefault();
      const item = options[selected];
      if (item && (!pending || item.kind === 'page')) open(item, modified);
    } else if (modified && event.key === 'k') {
      event.preventDefault();
      onClose();
    }
  }

  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-label="Search"
      tabIndex={-1}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onPointerDown={(event) => {
        pressedOutside.current = event.target === event.currentTarget;
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget && pressedOutside.current)
          onClose();
      }}
    >
      <div className={styles.panel}>
        <div className={styles.field}>
          <Search aria-hidden="true" />
          <input
            ref={input}
            className={styles.input}
            type="text"
            role="combobox"
            aria-expanded="true"
            aria-controls={listId}
            aria-autocomplete="list"
            aria-activedescendant={activeId}
            aria-label="Search posts, updates and people"
            placeholder="Search posts, updates and people"
            autoComplete="off"
            spellCheck={false}
            maxLength={SEARCH_MAX}
            value={text}
            onChange={(event) => {
              setText(event.target.value);
              setActive(0);
            }}
            onKeyDown={onKeyDown}
          />
          <button
            type="button"
            className={styles.close}
            aria-label="Close search"
            onClick={onClose}
          >
            Esc
          </button>
        </div>

        <div
          className={styles.list}
          id={listId}
          role="listbox"
          aria-label="Results"
          aria-busy={pending || undefined}
        >
          {shown.map((group, groupAt) => {
            const before = shown
              .slice(0, groupAt)
              .reduce((count, { items }) => count + items.length, 0);
            return (
              <div
                key={group.label}
                role="group"
                aria-label={group.label}
                className={styles.group}
              >
                <div className={styles.groupLabel} aria-hidden="true">
                  {group.label}
                </div>
                {group.items.map((item, itemAt) => {
                  const at = before + itemAt;
                  const Icon = iconOf(item);
                  return (
                    <div
                      key={item.id}
                      id={optionId(at)}
                      role="option"
                      aria-selected={at === selected}
                      className={styles.option}
                      onPointerMove={() => {
                        if (at !== selected) setActive(at);
                      }}
                      onClick={(event) =>
                        open(item, event.metaKey || event.ctrlKey)
                      }
                    >
                      <Icon className={styles.icon} aria-hidden="true" />
                      <Label label={item.label} text={text} />
                      {item.hint && (
                        <span className={styles.hint}>{item.hint}</span>
                      )}
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>

        {pending && options.length === 0 && (
          <p className={styles.note}>Searching…</p>
        )}
        {searching && !pending && !failed && options.length === 0 && (
          <p className={styles.note}>Nothing matches “{text.trim()}”.</p>
        )}
        {failed && (
          <p className={styles.note} role="alert">
            Part of the search failed. Try again.
          </p>
        )}

        <p className={styles.spoken} role="status">
          {searching &&
            !pending &&
            `${options.length} ${options.length === 1 ? 'result' : 'results'}`}
        </p>

        <footer className={styles.footer} aria-hidden="true">
          <span>
            <kbd className={styles.key}>↑</kbd>
            <kbd className={styles.key}>↓</kbd> Move
          </span>
          <span>
            <kbd className={styles.key}>↵</kbd> Open
          </span>
          <span>
            <kbd className={styles.key}>{modifier} ↵</kbd> New tab
          </span>
        </footer>
      </div>
    </dialog>
  );
}
