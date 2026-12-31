'use client';

import {
  useLayoutEffect,
  useRef,
  type RefObject,
  type ToggleEvent,
} from 'react';

import { anchorBelow, keepAnchored } from './anchor';

export function useAnchored(
  trigger: RefObject<HTMLElement | null>,
  place = anchorBelow,
) {
  const stop = useRef<(() => void) | null>(null);
  const opened = useRef<HTMLElement | null>(null);

  useLayoutEffect(
    () => () => {
      stop.current?.();
      if (opened.current?.isConnected) opened.current.hidePopover();
    },
    [],
  );

  return (event: ToggleEvent<HTMLElement>) => {
    const panel = event.currentTarget;
    const opens = event.newState === 'open';
    stop.current?.();
    stop.current = opens ? keepAnchored(panel, trigger.current, place) : null;
    opened.current = opens ? panel : null;
  };
}
