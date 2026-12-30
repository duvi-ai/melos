'use client';

import { ChevronRight } from 'lucide-react';
import Link from 'next/link';
import { useRef, type MouseEvent, type ReactNode } from 'react';

import { isPlainClick } from '@/shared/lib/plain-click';
import { isPlainPress } from '@/shared/lib/plain-press';
import styles from './data-table.module.css';

export function OpenRow({
  href,
  label,
  open,
  onOpen,
  children,
}: {
  href: string;
  label: string;
  open?: boolean;
  onOpen?: () => void;
  children: ReactNode;
}) {
  const link = useRef<HTMLAnchorElement>(null);

  function follow(event: MouseEvent<HTMLTableRowElement>) {
    if (!isPlainPress(event)) return;
    link.current?.dispatchEvent(
      new window.MouseEvent('click', {
        bubbles: true,
        cancelable: true,
        metaKey: event.metaKey,
        ctrlKey: event.ctrlKey,
        shiftKey: event.shiftKey,
      }),
    );
  }

  function openHere(event: MouseEvent<HTMLAnchorElement>) {
    if (!onOpen || !isPlainClick(event)) return;
    event.preventDefault();
    onOpen();
  }

  return (
    <tr
      className={styles.openRow}
      data-open={open || undefined}
      onClick={follow}
    >
      {children}
      <td className={styles.openCell}>
        <Link
          ref={link}
          className={styles.openLink}
          href={href}
          aria-label={label}
          onClick={openHere}
        >
          <ChevronRight aria-hidden="true" />
        </Link>
      </td>
    </tr>
  );
}
