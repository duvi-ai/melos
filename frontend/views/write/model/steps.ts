const MOST_STEPS = 200;

export type Steps = { texts: string[]; at: number };

export function firstStep(text: string): Steps {
  return { texts: [text], at: 0 };
}

export function addStep(steps: Steps, text: string): Steps {
  if (steps.texts[steps.at] === text) return steps;
  const texts = [...steps.texts.slice(0, steps.at + 1), text].slice(
    -MOST_STEPS,
  );
  return { texts, at: texts.length - 1 };
}

export function canUndo({ texts, at }: Steps, text: string): boolean {
  return at > 0 || texts[at] !== text;
}

export function canRedo({ texts, at }: Steps, text: string): boolean {
  return at < texts.length - 1 && texts[at] === text;
}

export function undo(steps: Steps, text: string): Steps {
  const { texts, at } = addStep(steps, text);
  return { texts, at: Math.max(0, at - 1) };
}

export function redo({ texts, at }: Steps): Steps {
  return { texts, at: Math.min(texts.length - 1, at + 1) };
}

export function endOfChange(before: string, after: string): number {
  let tail = 0;
  const most = Math.min(before.length, after.length);
  while (tail < most && before.at(-1 - tail) === after.at(-1 - tail)) tail += 1;
  return after.length - tail;
}
