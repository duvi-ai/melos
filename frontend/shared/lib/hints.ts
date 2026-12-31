import { anchorBelowCenter } from './anchor';

const WAIT_MS = 500;
const LEAVE_MS = 100;
const WARM_MS = 300;

function hinted(target: EventTarget | null): HTMLElement | null {
  return target instanceof Element
    ? target.closest<HTMLElement>('[data-hint]')
    : null;
}

function hasMenuOpen(trigger: HTMLElement): boolean {
  return (
    trigger instanceof HTMLButtonElement &&
    Boolean(trigger.popoverTargetElement?.matches(':popover-open'))
  );
}

export function watchHints(panel: HTMLElement): () => void {
  let asked: HTMLElement | null = null;
  let timer: number | undefined;
  let hiddenAt = -WARM_MS;

  function show() {
    if (!asked?.isConnected || !asked.dataset.hint || hasMenuOpen(asked))
      return;
    panel.textContent = asked.dataset.hint;
    panel.togglePopover(true);
    anchorBelowCenter(panel, asked);
  }

  function hide() {
    window.clearTimeout(timer);
    asked = null;
    if (!panel.matches(':popover-open')) return;
    panel.hidePopover();
    hiddenAt = performance.now();
  }

  function ask(trigger: HTMLElement) {
    window.clearTimeout(timer);
    if (trigger === asked && panel.matches(':popover-open')) return;
    const isWarm =
      panel.matches(':popover-open') || performance.now() - hiddenAt < WARM_MS;
    asked = trigger;
    timer = window.setTimeout(show, isWarm ? 0 : WAIT_MS);
  }

  function onPointerOver({ target, pointerType }: PointerEvent) {
    if (pointerType === 'touch') return;
    if (target === panel) {
      window.clearTimeout(timer);
      return;
    }
    const trigger = hinted(target);
    if (trigger) ask(trigger);
    else if (asked) {
      window.clearTimeout(timer);
      timer = window.setTimeout(hide, LEAVE_MS);
    }
  }

  function onFocusIn({ target }: FocusEvent) {
    const trigger = hinted(target);
    if (trigger?.matches(':focus-visible')) ask(trigger);
    else hide();
  }

  const listening = new AbortController();
  const { signal } = listening;
  document.addEventListener('pointerover', onPointerOver, { signal });
  document.addEventListener('focusin', onFocusIn, { signal });
  document.addEventListener('focusout', hide, { signal });
  document.addEventListener('pointerdown', hide, { signal, capture: true });
  document.addEventListener('keydown', hide, { signal, capture: true });
  document.addEventListener('scroll', hide, { signal, capture: true });
  return () => {
    listening.abort();
    window.clearTimeout(timer);
  };
}
