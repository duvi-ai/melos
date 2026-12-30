import { useEffect, type RefObject } from 'react';

const STILL = '(prefers-reduced-motion: reduce)';
const PULL = 170;
const DRAG = 8;
const NUDGE = 150;
const FAR = 160;
const LONGEST_FRAME = 0.032;

const between = (value: number, most: number) =>
  Math.max(-most, Math.min(most, value));

function caretOf(field: HTMLInputElement, pen: CanvasRenderingContext2D) {
  const box = field.getBoundingClientRect();
  const style = getComputedStyle(field);
  const start = parseFloat(style.paddingLeft);
  pen.font = style.font;
  const typed = pen.measureText(field.value).width;
  return {
    x: box.left + Math.min(start + typed, box.width - start),
    y: box.top + box.height / 2,
  };
}

export function useLively(
  actorRef: RefObject<HTMLElement | null>,
  faceRef: RefObject<SVGElement | null>,
) {
  useEffect(() => {
    const actor = actorRef.current;
    const face = faceRef.current;
    const pen = document.createElement('canvas').getContext('2d');
    if (!actor || !face || !pen) return;

    const stop = new AbortController();
    const { signal } = stop;
    const still = window.matchMedia(STILL);
    const at = { x: 0, y: 0 };
    const speed = { x: 0, y: 0 };
    let held: { x: number; y: number } | null = null;
    let frame = 0;
    let before = 0;

    function pose() {
      if (!actor) return;
      const stretch = between(held ? -at.y / 500 : speed.y / 2600, 0.3);
      actor.style.translate = `${at.x}px ${at.y}px`;
      actor.style.rotate = `${between(at.x * 0.12, 25)}deg`;
      actor.style.scale = `${1 - stretch / 2} ${1 + stretch}`;
    }

    function rest() {
      at.x = at.y = speed.x = speed.y = 0;
      for (const name of ['translate', 'rotate', 'scale'])
        actor?.style.removeProperty(name);
    }

    function spring(now: number) {
      const passed = Math.min(LONGEST_FRAME, (now - before) / 1000);
      before = now;
      for (const axis of ['x', 'y'] as const) {
        speed[axis] += (-at[axis] * PULL - speed[axis] * DRAG) * passed;
        at[axis] += speed[axis] * passed;
      }
      if (Math.hypot(at.x, at.y) < 0.2 && Math.hypot(speed.x, speed.y) < 4) {
        frame = 0;
        rest();
        return;
      }
      pose();
      frame = requestAnimationFrame(spring);
    }

    function swing() {
      if (frame) return;
      before = performance.now();
      frame = requestAnimationFrame(spring);
    }

    function look(x: number, y: number) {
      if (!actor || !face || still.matches) return;
      const box = actor.getBoundingClientRect();
      const right = x - box.left - box.width / 2;
      const down = y - box.top - box.height / 2;
      const distance = Math.hypot(right, down) || 1;
      const reach = Math.min(1, distance / FAR) / distance;
      face.style.transform = `translate(${right * reach * 7}px, ${down * reach * 6}px)`;
    }

    function watch({ target }: Event) {
      if (!pen || !(target instanceof HTMLInputElement)) return;
      const caret = caretOf(target, pen);
      look(caret.x, caret.y);
    }

    function follow({ clientX, clientY }: PointerEvent) {
      look(clientX, clientY);
      if (!held) return;
      at.x = clientX - held.x;
      at.y = clientY - held.y;
      pose();
    }

    function grab(event: PointerEvent) {
      if (!actor || still.matches || event.button !== 0) return;
      event.preventDefault();
      actor.setPointerCapture(event.pointerId);
      actor.toggleAttribute('data-held', true);
      cancelAnimationFrame(frame);
      frame = 0;
      speed.x = speed.y = 0;
      held = { x: event.clientX - at.x, y: event.clientY - at.y };
    }

    function letGo() {
      if (!held) return;
      held = null;
      actor?.removeAttribute('data-held');
      swing();
    }

    function nudge(event: Event) {
      if (!(event.target instanceof HTMLInputElement)) return;
      watch(event);
      if (still.matches || held) return;
      speed.y -= NUDGE;
      swing();
    }

    window.addEventListener('pointermove', follow, { signal });
    document.addEventListener('focusin', watch, { signal });
    document.addEventListener('input', nudge, { signal });
    actor.addEventListener('pointerdown', grab, { signal });
    actor.addEventListener('lostpointercapture', letGo, { signal });

    return () => {
      stop.abort();
      cancelAnimationFrame(frame);
    };
  }, [actorRef, faceRef]);
}
