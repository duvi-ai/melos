'use client';

import { useLayoutEffect, type RefObject } from 'react';

export function useSteadyScroll(ref: RefObject<HTMLElement | null>) {
  useLayoutEffect(() => {
    const box = ref.current;
    const rows = box?.firstElementChild;
    if (!box || !rows) return;
    const scroller = box;
    const items = rows.children;

    let held: { item: Element; top: number }[] = [];
    let settled = { at: NaN, height: NaN, view: NaN };

    function topOf(item: Element) {
      return (
        item.getBoundingClientRect().top - scroller.getBoundingClientRect().top
      );
    }

    function inView(item: Element) {
      const { top, bottom } = item.getBoundingClientRect();
      const view = scroller.getBoundingClientRect();
      return bottom > view.top && top < view.bottom;
    }

    function hasFocus(item: Element) {
      return item.contains(document.activeElement);
    }

    function hold() {
      held = Array.from(items)
        .filter(inView)
        .sort((one, other) => Number(hasFocus(other)) - Number(hasFocus(one)))
        .map((item) => ({ item, top: topOf(item) }));
    }

    function steady() {
      const follows = scroller.scrollTop > -1 && !hasFocus(scroller);
      const still = held.find(({ item }) => item.isConnected);
      if (still && !follows)
        scroller.scrollTop += topOf(still.item) - still.top;
      settled = {
        at: scroller.scrollTop,
        height: scroller.scrollHeight,
        view: scroller.clientHeight,
      };
      hold();
    }

    function holdUnlessGrown() {
      if (
        scroller.scrollHeight === settled.height &&
        scroller.clientHeight === settled.view
      )
        hold();
    }

    function onScroll() {
      if (scroller.scrollTop !== settled.at) holdUnlessGrown();
    }

    const sizes = new ResizeObserver(steady);
    sizes.observe(scroller);
    sizes.observe(rows);
    const changes = new MutationObserver(steady);
    changes.observe(rows, { childList: true });
    scroller.addEventListener('scroll', onScroll, { passive: true });
    scroller.addEventListener('focusin', holdUnlessGrown);
    return () => {
      sizes.disconnect();
      changes.disconnect();
      scroller.removeEventListener('scroll', onScroll);
      scroller.removeEventListener('focusin', holdUnlessGrown);
    };
  }, [ref]);
}
