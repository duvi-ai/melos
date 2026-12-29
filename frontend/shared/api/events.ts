import { backendPath } from './browser';

type Handlers = Record<string, (data: unknown) => void>;

export function openEvents(
  path: string,
  handlers: Handlers,
  onOpen: () => void,
  onClosed: () => void,
): () => void {
  const source = new EventSource(backendPath(path));
  for (const [name, handle] of Object.entries(handlers)) {
    source.addEventListener(name, (event) => {
      handle(JSON.parse((event as MessageEvent<string>).data));
    });
  }
  source.addEventListener('open', onOpen);
  source.addEventListener('error', () => {
    if (source.readyState === EventSource.CLOSED) onClosed();
  });
  return () => source.close();
}
