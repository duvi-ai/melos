'use client';

import { Ellipsis } from 'lucide-react';
import { useId, useRef, type ReactNode } from 'react';

import { anchorBelow } from '@/shared/lib/anchor';
import styles from './ActionMenu.module.css';
import { Button } from './Button';
import { IconButton } from './IconButton';

export type MenuItem = {
  label: string;
  icon?: ReactNode;
  danger?: boolean;
  onSelect: () => void;
};

export function ActionMenu({
  label,
  items,
  disabled,
  children,
}: {
  label: string;
  items: MenuItem[];
  disabled?: boolean;
  children?: ReactNode;
}) {
  const menuId = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const shared = {
    ref: trigger,
    disabled,
    popoverTarget: menuId,
  };

  return (
    <>
      {children ? (
        <Button {...shared} variant="primary" size="small" type="button">
          {children}
        </Button>
      ) : (
        <IconButton {...shared} className={styles.trigger} label={label}>
          <Ellipsis aria-hidden="true" />
        </IconButton>
      )}
      <div
        ref={menu}
        aria-label={label}
        className={styles.menu}
        id={menuId}
        onBeforeToggle={(event) => {
          if (event.newState === 'open')
            anchorBelow(event.currentTarget, trigger.current);
        }}
        onToggle={(event) => {
          if (event.newState === 'open')
            event.currentTarget.querySelector('button')?.focus();
        }}
        popover="auto"
        role="group"
      >
        {items.map((item) => (
          <button
            key={item.label}
            className={styles.item}
            data-danger={item.danger || undefined}
            onClick={() => {
              menu.current?.hidePopover();
              item.onSelect();
            }}
            type="button"
          >
            {item.icon}
            {item.label}
          </button>
        ))}
      </div>
    </>
  );
}
