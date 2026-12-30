'use client';

import { Check, ListFilter } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';

import { anchorBelow } from '@/shared/lib/anchor';
import { Input } from '@/shared/ui/field/Input';
import styles from './FilterMenu.module.css';
import { IconButton } from './IconButton';

export type FilterGroup = {
  label: string;
  value: string;
  options: { value: string; label: string }[];
  find?: { label: string; text: string; onChange: (text: string) => void };
  onPick: (value: string) => void;
};

export function FilterMenu({
  groups,
  active,
}: {
  groups: FilterGroup[];
  active: boolean;
}) {
  const menuId = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    function follow() {
      if (menu.current) anchorBelow(menu.current, trigger.current);
    }
    window.addEventListener('resize', follow);
    return () => window.removeEventListener('resize', follow);
  }, [open]);

  return (
    <>
      <IconButton
        ref={trigger}
        className={styles.trigger}
        data-active={active || undefined}
        label={active ? 'Filter, on' : 'Filter'}
        popoverTarget={menuId}
      >
        <ListFilter aria-hidden="true" />
      </IconButton>
      <div
        ref={menu}
        aria-label="Filter"
        className={styles.menu}
        id={menuId}
        onBeforeToggle={(event) => {
          if (event.newState === 'open')
            anchorBelow(event.currentTarget, trigger.current);
        }}
        onToggle={(event) => {
          const opened = event.newState === 'open';
          setOpen(opened);
          if (opened)
            event.currentTarget
              .querySelector<HTMLElement>('[aria-pressed="true"]')
              ?.focus();
          else groups.forEach(({ find }) => find?.onChange(''));
        }}
        popover="auto"
        role="group"
      >
        {groups.map((group) => (
          <div
            key={group.label}
            aria-label={group.label}
            className={styles.group}
            role="group"
          >
            <span className={styles.heading} aria-hidden="true">
              {group.label}
            </span>
            {group.find && (
              <Input
                type="search"
                className={styles.find}
                aria-label={group.find.label}
                placeholder={group.find.label}
                value={group.find.text}
                onChange={(event) => group.find?.onChange(event.target.value)}
              />
            )}
            {group.options.map((option) => (
              <button
                key={option.value}
                aria-pressed={option.value === group.value}
                className={styles.item}
                onClick={() => {
                  menu.current?.hidePopover();
                  group.onPick(option.value);
                }}
                type="button"
              >
                <span className={styles.label}>{option.label}</span>
                {option.value === group.value && <Check aria-hidden="true" />}
              </button>
            ))}
            {group.options.length === 0 && (
              <p className={styles.none}>Nothing found</p>
            )}
          </div>
        ))}
      </div>
    </>
  );
}
