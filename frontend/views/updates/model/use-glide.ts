'use client';

import { useLayoutEffect, useRef } from 'react';

const GLIDE_MS = 180;
const GLIDE_EASING = 'cubic-bezier(0.2, 0, 0, 1)';

type Point = { x: number; y: number };

function middles(stage: HTMLElement): Map<string, Point> {
  const from = stage.getBoundingClientRect();
  return new Map(
    [...stage.querySelectorAll<HTMLElement>('[data-update]')].map((node) => {
      const box = node.getBoundingClientRect();
      return [
        node.dataset.update ?? '',
        {
          x: box.left + box.width / 2 - from.left,
          y: box.top + box.height / 2 - from.top,
        },
      ];
    }),
  );
}

export function useGlide(shownId: string) {
  const stage = useRef<HTMLDivElement>(null);
  const before = useRef(new Map<string, Point>());

  useLayoutEffect(() => {
    const node = stage.current;
    if (!node) return;
    const after = middles(node);
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!still && before.current.size > 0) {
      node.querySelectorAll<HTMLElement>('[data-update]').forEach((moved) => {
        const id = moved.dataset.update ?? '';
        const was = before.current.get(id);
        const is = after.get(id);
        const start = was && is ? `${was.x - is.x}px ${was.y - is.y}px` : '0 0';
        moved.animate(
          [
            { translate: start, opacity: was ? 0.6 : 0 },
            { translate: '0 0', opacity: 1 },
          ],
          { duration: GLIDE_MS, easing: GLIDE_EASING },
        );
      });
    }
    before.current = after;

    const observer = new ResizeObserver(() => {
      before.current = middles(node);
    });
    observer.observe(node);
    return () => observer.disconnect();
  }, [shownId]);

  return stage;
}
