import type { CloseUpdate } from '@/entities/update';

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

const LEAST_SCORE = 30;
const THINNEST = 1.5;
const THICKEST = 7.5;
const FAINTEST = 0.3;
const STRONGEST = 0.95;

export type PlacedUpdate = CloseUpdate & {
  spot: Spot;
  width: number;
  opacity: number;
};

export function placeAround(close: CloseUpdate[]): PlacedUpdate[] {
  const layout = LAYOUTS[Math.min(close.length, LAYOUTS.length) - 1] ?? [];
  const newestFirst = [...close]
    .slice(0, layout.length)
    .sort((one, other) =>
      other.update.created_at.localeCompare(one.update.created_at),
    );
  return newestFirst.map((item, index) => {
    const share = Math.max(0, item.score - LEAST_SCORE) / (100 - LEAST_SCORE);
    return {
      ...item,
      spot: SPOTS[layout[index]],
      width: THINNEST + (THICKEST - THINNEST) * share ** 1.5,
      opacity: FAINTEST + (STRONGEST - FAINTEST) * share,
    };
  });
}

export function closenessLabel(score: number): string {
  if (score > 85) return 'very close';
  if (score > 60) return 'close';
  return 'a little close';
}
