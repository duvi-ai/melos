import { MOST_QUOTE_CHARACTERS } from '@/entities/comment';

export type Quote = { text: string; start: number };

export function findQuote(text: string, quote: Quote): number | null {
  let nearest: number | null = null;
  let at = text.indexOf(quote.text);
  while (at !== -1) {
    if (
      nearest === null ||
      Math.abs(at - quote.start) < Math.abs(nearest - quote.start)
    )
      nearest = at;
    at = text.indexOf(quote.text, at + 1);
  }
  return nearest;
}

export function readSelectedQuote(within: HTMLElement): Quote | null {
  const selection = window.getSelection();
  if (!selection || selection.isCollapsed || selection.rangeCount === 0)
    return null;

  const chosen = selection.getRangeAt(0);
  if (!within.contains(chosen.commonAncestorContainer)) return null;

  const before = document.createRange();
  before.selectNodeContents(within);
  before.setEnd(chosen.startContainer, chosen.startOffset);

  const raw = chosen.toString();
  const text = raw.trim().slice(0, MOST_QUOTE_CHARACTERS).trimEnd();
  if (!text) return null;
  const leading = raw.length - raw.trimStart().length;
  return { text, start: before.toString().length + leading };
}

export function isPressIn(within: HTMLElement): boolean {
  const selection = window.getSelection();
  return Boolean(
    selection?.isCollapsed && within.contains(selection.anchorNode),
  );
}
