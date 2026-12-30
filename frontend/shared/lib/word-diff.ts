export type DiffPart = { kind: 'same' | 'added' | 'removed'; text: string };

function wordsOf(text: string): string[] {
  return text.match(/\s*\n\s*|\S+[^\S\n]*|[^\S\n]+/g) ?? [];
}

function isSame(one: string | undefined, other: string | undefined): boolean {
  return one !== undefined && one.trimEnd() === other?.trimEnd();
}

function sharedLengths(before: string[], after: string[]): Uint16Array[] {
  const lengths = Array.from(
    { length: before.length + 1 },
    () => new Uint16Array(after.length + 1),
  );
  for (let i = before.length - 1; i >= 0; i -= 1)
    for (let j = after.length - 1; j >= 0; j -= 1)
      lengths[i][j] = isSame(before[i], after[j])
        ? lengths[i + 1][j + 1] + 1
        : Math.max(lengths[i + 1][j], lengths[i][j + 1]);
  return lengths;
}

export function diffWords(before: string, after: string): DiffPart[] {
  const [old, now] = [wordsOf(before), wordsOf(after)];
  let start = 0;
  while (isSame(old[start], now[start])) start += 1;
  let end = 0;
  while (
    end < Math.min(old.length, now.length) - start &&
    isSame(old[old.length - 1 - end], now[now.length - 1 - end])
  )
    end += 1;

  const parts: DiffPart[] = [];
  function add(kind: DiffPart['kind'], text: string) {
    const last = parts.at(-1);
    if (last?.kind === kind) last.text += text;
    else if (text) parts.push({ kind, text });
  }

  const removed = old.slice(start, old.length - end);
  const added = now.slice(start, now.length - end);
  const lengths = sharedLengths(removed, added);

  add('same', now.slice(0, start).join(''));
  let [i, j] = [0, 0];
  while (i < removed.length || j < added.length) {
    if (isSame(removed[i], added[j])) {
      add('same', added[j]);
      i += 1;
      j += 1;
    } else if (
      i < removed.length &&
      (j === added.length || lengths[i + 1][j] >= lengths[i][j + 1])
    ) {
      add('removed', removed[i]);
      i += 1;
    } else {
      add('added', added[j]);
      j += 1;
    }
  }
  add('same', now.slice(now.length - end).join(''));
  return parts;
}
