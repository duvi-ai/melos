import type { MouseEvent } from 'react';

const INTERACTIVE =
  'a, button, input, select, textarea, label, summary, dialog, [popover]';

export function isPlainPress({ target }: MouseEvent): boolean {
  if (target instanceof Element && target.closest(INTERACTIVE)) return false;
  return window.getSelection()?.isCollapsed !== false;
}
