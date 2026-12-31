'use client';

import { useLayoutEffect, useRef, useState } from 'react';

import type { UpdateMap } from '@/entities/update';
import {
  MIDDLE,
  placeAround,
  pointsOf,
  type PlacedUpdate,
  type Point,
} from './map-layout';

const WALK_MS = 460;
const FROM_OUTSIDE = 1.25;

function between(from: Point, to: Point, share: number): Point {
  return {
    x: from.x + (to.x - from.x) * share,
    y: from.y + (to.y - from.y) * share,
  };
}

function withDots(
  points: ReadonlyMap<string, Point>,
  placed: PlacedUpdate[],
  stage: HTMLElement,
): Map<string, Point> {
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const all = new Map(points);
  for (const { update, dots } of placed) {
    const middle = points.get(update.id);
    if (!middle) continue;
    for (const { update: further, offset } of dots)
      all.set(further.id, {
        x: middle.x + (offset.x * rem * 100) / stage.clientWidth,
        y: middle.y + (offset.y * rem * 100) / stage.clientHeight,
      });
  }
  return all;
}

function draw(
  stage: HTMLElement,
  points: ReadonlyMap<string, Point>,
  from: ReadonlyMap<string, Point>,
  share: number,
) {
  stage.style.setProperty('--walked', `${share}`);
  stage.querySelectorAll<HTMLElement>('[data-update]').forEach((node) => {
    const id = node.dataset.update ?? '';
    const point = points.get(id);
    if (!point) return;
    node.style.setProperty('--x', `${point.x}%`);
    node.style.setProperty('--y', `${point.y}%`);
    node.style.setProperty('--seen', from.has(id) ? '1' : `${share}`);
  });
  stage.querySelectorAll<SVGLineElement>('line[data-from]').forEach((line) => {
    const from = points.get(line.dataset.from ?? '');
    const to = points.get(line.dataset.to ?? '');
    if (!from || !to) return;
    line.setAttribute('x1', `${from.x}`);
    line.setAttribute('y1', `${from.y}`);
    line.setAttribute('x2', `${to.x}`);
    line.setAttribute('y2', `${to.y}`);
  });
}

export function useWalk(map: UpdateMap) {
  const stage = useRef<HTMLDivElement>(null);
  const walk = useRef({
    updateId: map.update.id,
    startedAt: -Infinity,
    from: new Map<string, Point>(),
    points: new Map<string, Point>(),
    placed: [] as PlacedUpdate[],
  });
  const [shown, setShown] = useState(() => ({
    map,
    placed: placeAround(map, null),
  }));
  let { placed } = shown;
  if (shown.map !== map) {
    placed = placeAround(map, {
      updateId: shown.map.update.id,
      placed: shown.placed,
    });
    setShown({ map, placed });
  }

  useLayoutEffect(() => {
    const node = stage.current;
    if (!node) return;
    const updateId = map.update.id;
    const { current } = walk;
    if (current.updateId !== updateId) {
      current.updateId = updateId;
      current.startedAt = window.matchMedia('(prefers-reduced-motion: reduce)')
        .matches
        ? -Infinity
        : performance.now();
      current.from = withDots(current.points, current.placed, node);
    }
    current.placed = placed;

    const goals = pointsOf(updateId, placed);
    let frame = 0;
    const step = () => {
      const passed = (performance.now() - current.startedAt) / WALK_MS;
      const share = 1 - (1 - Math.min(1, passed)) ** 3;
      current.points = new Map(
        [...goals].map(([id, goal]) => [
          id,
          between(
            current.from.get(id) ?? between(MIDDLE, goal, FROM_OUTSIDE),
            goal,
            share,
          ),
        ]),
      );
      draw(node, current.points, current.from, share);
      if (passed < 1) frame = requestAnimationFrame(step);
    };
    step();
    return () => cancelAnimationFrame(frame);
  }, [map, placed]);

  return { stage, placed };
}
