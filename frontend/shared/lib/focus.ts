export function keyboardFocused(element: Element | null): boolean {
  return element instanceof HTMLElement && element.matches(':focus-visible');
}

export function returnFocus(element: Element | null, keyboard: boolean) {
  if (!(element instanceof HTMLElement) || !element.isConnected) return;
  element.focus({ preventScroll: true, focusVisible: keyboard });
}
