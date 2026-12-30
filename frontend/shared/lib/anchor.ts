const GAP = 6;

function sizeOf(panel: HTMLElement): { width: number; height: number } {
  const { display, visibility } = panel.style;
  panel.style.visibility = 'hidden';
  panel.style.display = 'block';
  panel.style.removeProperty('--anchor-room');
  const { width, height } = panel.getBoundingClientRect();
  panel.style.display = display;
  panel.style.visibility = visibility;
  return { width, height };
}

function placeBelow(panel: HTMLElement, trigger: DOMRect, height: number) {
  const fits = trigger.bottom + GAP + height <= window.innerHeight - GAP;
  const fitsAbove = trigger.top - GAP - height >= GAP;
  const above = !fits && fitsAbove;
  panel.style.top = above ? 'auto' : `${trigger.bottom + GAP}px`;
  panel.style.bottom = above
    ? `${window.innerHeight - trigger.top + GAP}px`
    : 'auto';
  const room = above ? trigger.top : window.innerHeight - trigger.bottom;
  panel.style.setProperty('--anchor-room', `${room - 2 * GAP}px`);
}

export function anchorBelowStart(
  panel: HTMLElement,
  trigger: HTMLElement | null,
) {
  const rect = trigger?.getBoundingClientRect();
  if (!rect) return;
  const { width, height } = sizeOf(panel);
  const furthest = window.innerWidth - width - GAP;
  placeBelow(panel, rect, height);
  panel.style.left = `${Math.max(GAP, Math.min(rect.left, furthest))}px`;
}

export function anchorBelow(panel: HTMLElement, trigger: HTMLElement | null) {
  const rect = trigger?.getBoundingClientRect();
  if (!rect) return;
  const { width, height } = sizeOf(panel);
  const fromTrigger = window.innerWidth - rect.right;
  const overflows = fromTrigger + width > window.innerWidth - GAP;
  const right = overflows ? (window.innerWidth - width) / 2 : fromTrigger;
  placeBelow(panel, rect, height);
  panel.style.right = `${Math.max(GAP, right)}px`;
}

export function anchorAbove(panel: HTMLElement, trigger: HTMLElement | null) {
  const rect = trigger?.getBoundingClientRect();
  if (!rect) return;
  panel.style.bottom = `${window.innerHeight - rect.top + GAP}px`;
  panel.style.left = `${Math.max(GAP, rect.left)}px`;
}
