export const SIDEBAR_COOKIE = 'melos_sidebar_collapsed';
export const CHAT_COOKIE = 'melos_chat_open';

const MAX_AGE = 604800;

export function persistShellState(name: string, value: boolean) {
  const secure = window.location.protocol === 'https:' ? ';secure' : '';
  document.cookie = `${name}=${value};path=/;max-age=${MAX_AGE};samesite=lax${secure}`;
}
