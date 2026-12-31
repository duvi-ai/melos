import type { ErrorEvent } from '@sentry/nextjs';
import { findSourceMap } from 'node:module';

const ABOVE_PROJECT = /^(\.\.\/)+/;

export function withOriginalFrames(event: ErrorEvent): ErrorEvent {
  for (const exception of event.exception?.values ?? []) {
    for (const frame of exception.stacktrace?.frames ?? []) {
      const { filename, lineno, colno } = frame;
      if (!filename || !lineno || !colno) continue;
      const original = findSourceMap(filename)?.findOrigin(lineno, colno);
      if (!original || !('fileName' in original) || !original.fileName)
        continue;
      frame.filename = original.fileName.replace(ABOVE_PROJECT, '');
      frame.lineno = original.lineNumber;
      frame.colno = original.columnNumber;
      frame.in_app = !frame.filename.includes('node_modules');
      delete frame.abs_path;
      delete frame.pre_context;
      delete frame.context_line;
      delete frame.post_context;
    }
  }
  return event;
}
