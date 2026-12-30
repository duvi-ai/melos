const HALF_LINK = /\[([^\]\n]*)(?:\](?:\([^)\n]*)?)?$/;
const HALF_MARK = /[*_`~]+$/;
const ONLY_MARKS = /\n[ \t]*[-*+=#>|\d.]+[ \t]*$/;

function closed(text: string, mark: string): string {
  const last = text.slice(text.lastIndexOf('\n\n') + 1);
  return last.split(mark).length % 2 === 0 ? `${text}${mark}` : text;
}

export function settleMarkdown(text: string): string {
  const settled = text
    .replace(ONLY_MARKS, '')
    .replace(HALF_LINK, '$1')
    .replace(HALF_MARK, '')
    .trimEnd();
  return closed(closed(settled, '**'), '`');
}
