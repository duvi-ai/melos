import type { CloseUpdate, Update, UpdateMap } from '@/entities/update';

const SPOTS = {
  topRight: { x: 75, y: 0, side: 'top' },
  rightUpper: { x: 100, y: 30, side: 'right' },
  right: { x: 100, y: 50, side: 'right' },
  rightLower: { x: 100, y: 70, side: 'right' },
  bottomRight: { x: 75, y: 100, side: 'bottom' },
  bottomLeft: { x: 25, y: 100, side: 'bottom' },
  leftLower: { x: 0, y: 70, side: 'left' },
  left: { x: 0, y: 50, side: 'left' },
  leftUpper: { x: 0, y: 30, side: 'left' },
  topLeft: { x: 25, y: 0, side: 'top' },
} as const;

type SpotName = keyof typeof SPOTS;

type Spot = (typeof SPOTS)[SpotName];

const LAYOUTS: SpotName[][] = [
  ['right'],
  ['right', 'left'],
  ['topRight', 'bottomRight', 'left'],
  ['topRight', 'bottomRight', 'bottomLeft', 'topLeft'],
  ['topRight', 'right', 'bottomRight', 'bottomLeft', 'topLeft'],
  ['topRight', 'right', 'bottomRight', 'bottomLeft', 'left', 'topLeft'],
  [
    'topRight',
    'rightUpper',
    'rightLower',
    'bottomRight',
    'bottomLeft',
    'left',
    'topLeft',
  ],
  [
    'topRight',
    'rightUpper',
    'rightLower',
    'bottomRight',
    'bottomLeft',
    'leftLower',
    'leftUpper',
    'topLeft',
  ],
];

export const MIDDLE = { x: 50, y: 50 };

const LEAST_SCORE = 30;
const THINNEST = 1.5;
const THICKEST = 7.5;
const FAINTEST = 0.3;
const STRONGEST = 0.95;

export type Point = { x: number; y: number };

export type PlacedUpdate = CloseUpdate & {
  spot: Spot;
  width: number;
  opacity: number;
  dots: { update: Update; offset: Point }[];
};

const DOT_OUT = 0.625;
const DOT_ASIDE = 3.25;

function placeDots(further: Update[], side: Spot['side']) {
  const out = side === 'right' || side === 'bottom' ? DOT_OUT : -DOT_OUT;
  return further.map((update, index) => {
    const aside = index === 0 ? -DOT_ASIDE : DOT_ASIDE;
    const offset =
      side === 'left' || side === 'right'
        ? { x: out, y: aside }
        : { x: aside, y: out };
    return { update, offset };
  });
}

function takeNearest(free: Spot[], { x, y }: Point): Spot {
  const [nearest] = [...free].sort(
    (one, other) =>
      Math.hypot(one.x - x, one.y - y) - Math.hypot(other.x - x, other.y - y),
  );
  free.splice(free.indexOf(nearest), 1);
  return nearest;
}

export function pointsOf(
  updateId: string,
  placed: PlacedUpdate[],
): Map<string, Point> {
  return new Map<string, Point>([
    [updateId, MIDDLE],
    ...placed.map(({ update, spot }) => [update.id, spot] as const),
  ]);
}

export function joinedTo(
  updateId: string,
  placed: PlacedUpdate[],
): Set<string> {
  return new Set(
    placed.flatMap(({ update: { id }, linked }) => {
      if (id === updateId) return [id, ...linked];
      return linked.includes(updateId) ? [id] : [];
    }),
  );
}

export function placeAround(
  { update: { id }, close }: UpdateMap,
  shown: { updateId: string; placed: PlacedUpdate[] } | null,
): PlacedUpdate[] {
  const around = close.slice(0, LAYOUTS.length);
  const free: Spot[] = (LAYOUTS[around.length - 1] ?? []).map(
    (name) => SPOTS[name],
  );
  const points: ReadonlyMap<string, Point> = shown
    ? pointsOf(shown.updateId, shown.placed)
    : new Map();
  const from = points.get(id) ?? MIDDLE;
  const spots = new Map<string, Spot>();
  for (const { update } of around) {
    const point = points.get(update.id);
    if (point)
      spots.set(
        update.id,
        takeNearest(free, {
          x: point.x - from.x + MIDDLE.x,
          y: point.y - from.y + MIDDLE.y,
        }),
      );
  }
  const newestFirst = [...around].sort((one, other) =>
    other.update.created_at.localeCompare(one.update.created_at),
  );
  return newestFirst.flatMap((item) => {
    const spot = spots.get(item.update.id) ?? free.shift();
    if (!spot) return [];
    const share = Math.max(0, item.score - LEAST_SCORE) / (100 - LEAST_SCORE);
    return {
      ...item,
      spot,
      width: THINNEST + (THICKEST - THINNEST) * share ** 1.5,
      opacity: FAINTEST + (STRONGEST - FAINTEST) * share,
      dots: placeDots(item.further, spot.side),
    };
  });
}

export function closenessLabel(score: number): string {
  if (score > 85) return 'very close';
  if (score > 60) return 'close';
  return 'a little close';
}
