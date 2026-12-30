import type { SearchItem } from './search-items';

const MOST_RECENT = 5;

function keyOf(organizationId: string, personId: string): string {
  return `melos-recent:${organizationId}:${personId}`;
}

function isItem(value: unknown): value is SearchItem {
  return (
    typeof value === 'object' &&
    value !== null &&
    ['id', 'kind', 'label', 'hint', 'href'].every(
      (field) => typeof Reflect.get(value, field) === 'string',
    )
  );
}

export function readRecent(
  organizationId: string,
  personId: string,
): SearchItem[] {
  try {
    const saved: unknown = JSON.parse(
      window.sessionStorage.getItem(keyOf(organizationId, personId)) ?? '[]',
    );
    return Array.isArray(saved) ? saved.filter(isItem) : [];
  } catch {
    return [];
  }
}

export function remember(
  organizationId: string,
  personId: string,
  item: SearchItem,
) {
  const others = readRecent(organizationId, personId).filter(
    ({ id }) => id !== item.id,
  );
  try {
    window.sessionStorage.setItem(
      keyOf(organizationId, personId),
      JSON.stringify([item, ...others].slice(0, MOST_RECENT)),
    );
  } catch {
    return;
  }
}
