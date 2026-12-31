const GAP = 6;

type Place = (panel: HTMLElement, trigger: HTMLElement | null) => void;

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

export function anchorBelowCenter(panel: HTMLElement, trigger: HTMLElement) {
  const rect = trigger.getBoundingClientRect();
  const { width, height } = sizeOf(panel);
  const furthest = window.innerWidth - width - GAP;
  const left = rect.left + (rect.width - width) / 2;
  placeBelow(panel, rect, height);
  panel.style.left = `${Math.max(GAP, Math.min(left, furthest))}px`;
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

export function keepAnchored(
  panel: HTMLElement,
  trigger: HTMLElement | null,
  place: Place,
): () => void {
  const follow = () => place(panel, trigger);
  const followScroll = (event: Event) => {
    if (!(event.target instanceof Node && panel.contains(event.target)))
      follow();
  };
  const sizes = new ResizeObserver(follow);
  for (let box = trigger; box; box = box.parentElement) sizes.observe(box);
  window.addEventListener('resize', follow);
  window.addEventListener('scroll', followScroll, true);
  follow();

  return () => {
    sizes.disconnect();
    window.removeEventListener('resize', follow);
    window.removeEventListener('scroll', followScroll, true);
  };
}
