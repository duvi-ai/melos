'use client';

import { useEffect, useRef, type RefObject, type ToggleEvent } from 'react';

import { anchorBelow, keepAnchored } from './anchor';

export function useAnchored(
  trigger: RefObject<HTMLElement | null>,
  place = anchorBelow,
) {
  const stop = useRef<(() => void) | null>(null);

  useEffect(() => () => stop.current?.(), []);

  return (event: ToggleEvent<HTMLElement>) => {
    stop.current?.();
    stop.current =
      event.newState === 'open'
        ? keepAnchored(event.currentTarget, trigger.current, place)
        : null;
  };
}
