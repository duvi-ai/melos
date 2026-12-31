'use client';

import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type RefObject,
} from 'react';

import { anchorBelowStart } from '@/shared/lib/anchor';
import { useAnchored } from '@/shared/lib/use-anchored';

const NAME = '@melos';
const BEGUN = /(?:^|\s)(@[a-z]*)$/i;

function findBegun(input: HTMLTextAreaElement): number | null {
  const caret = input.selectionStart;
  if (caret !== input.selectionEnd) return null;
  const begun = BEGUN.exec(input.value.slice(0, caret))?.[1].toLowerCase();
  return begun && begun !== NAME && NAME.startsWith(begun)
    ? caret - begun.length
    : null;
}

export function useMelosOffer(
  field: RefObject<HTMLTextAreaElement | null>,
  text: string,
  onType: (text: string) => void,
) {
  const panel = useRef<HTMLDivElement>(null);
  const caret = useRef<number | null>(null);
  const [offered, setOffered] = useState(false);
  const anchor = useAnchored(field, anchorBelowStart);

  useEffect(() => {
    panel.current?.togglePopover(offered);
  }, [offered]);

  useLayoutEffect(() => {
    if (caret.current === null) return;
    field.current?.setSelectionRange(caret.current, caret.current);
    caret.current = null;
  }, [field, text]);

  function take() {
    const input = field.current;
    const start = input && findBegun(input);
    setOffered(false);
    if (!input || start === null) return;
    const before = `${text.slice(0, start)}${NAME} `;
    caret.current = before.length;
    onType(before + text.slice(input.selectionStart).trimStart());
    input.focus();
  }

  function onKeyDown(event: KeyboardEvent): boolean {
    if (!offered || event.nativeEvent.isComposing) return false;
    if (event.key === 'Escape') setOffered(false);
    else if (event.key === 'Enter' || event.key === 'Tab') take();
    else return false;
    event.preventDefault();
    event.stopPropagation();
    return true;
  }

  return {
    panel,
    offered,
    anchor,
    look: (input: HTMLTextAreaElement) => setOffered(findBegun(input) !== null),
    close: () => setOffered(false),
    take,
    onKeyDown,
  };
}
