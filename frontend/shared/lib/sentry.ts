import type {
  ErrorEvent,
  EventHint,
  ExhaustiveDataCollection,
} from '@sentry/nextjs';

export type SentryTarget = { dsn: string; version: string };

const INTEGRATIONS = new Set([
  'BrowserApiErrors',
  'ContextLines',
  'Dedupe',
  'EventFilters',
  'FunctionToString',
  'GlobalHandlers',
  'LinkedErrors',
  'OnUncaughtException',
  'OnUnhandledRejection',
]);

const dataCollection = {
  userInfo: false,
  cookies: false,
  httpHeaders: { request: false, response: false },
  httpBodies: [],
  urlQueryParams: false,
  graphQL: { document: false, variables: false },
  genAI: { inputs: false, outputs: false },
  mcp: { inputs: false, outputs: false },
  databaseQueryData: false,
  queues: false,
  stackFrameVariables: false,
  frameContextLines: 5,
} satisfies ExhaustiveDataCollection;

const LEFT_THE_PAGE = new Set(['AbortError', 'ResponseAborted']);

function isExpected(error: unknown): boolean {
  if (!(error instanceof Error)) return false;
  const answeredByBackend = 'rid' in error && Boolean(error.rid);
  return answeredByBackend || LEFT_THE_PAGE.has(error.name);
}

function withoutPrivateText(
  event: ErrorEvent,
  { originalException }: EventHint,
): ErrorEvent | null {
  if (isExpected(originalException)) return null;
  for (const exception of event.exception?.values ?? []) {
    delete exception.value;
    for (const frame of exception.stacktrace?.frames ?? []) {
      frame.filename = frame.filename?.replace(/[?#].*/, '');
      frame.abs_path = frame.abs_path?.replace(/[?#].*/, '');
    }
  }
  delete event.message;
  delete event.extra;
  delete event.request;
  delete event.contexts?.nextjs?.request_path;
  return event;
}

export function sentryOptions({ dsn, version }: SentryTarget) {
  return {
    dsn,
    release: version ? `melos@${version}` : undefined,
    environment: version ? 'production' : 'development',
    integrations: <T extends { name: string }>(defaults: T[]) =>
      defaults.filter(({ name }) => INTEGRATIONS.has(name)),
    dataCollection,
    maxBreadcrumbs: 0,
    sendClientReports: false,
    beforeSend: withoutPrivateText,
  };
}
