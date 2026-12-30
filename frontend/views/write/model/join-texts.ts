const PARAGRAPH = /\n{2,}/;

export function joinTexts(mine: string, theirs: string): string {
  const kept = new Set(mine.split(PARAGRAPH));
  const missing = theirs.split(PARAGRAPH).filter((part) => !kept.has(part));
  return [mine, ...missing].join('\n\n');
}
