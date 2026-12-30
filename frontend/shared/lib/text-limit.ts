export function overLimit(text: string, most: number): string | null {
  const over = text.trim().length - most;
  return over > 0
    ? `${most.toLocaleString('en')} characters is the most. This is ${over.toLocaleString('en')} over.`
    : null;
}
