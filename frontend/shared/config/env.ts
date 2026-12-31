import 'server-only';

function required(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is not set`);
  return value;
}

export const backendUrl = () => required('BACKEND_URL');
export const publicUrl = () => required('PUBLIC_URL');
export const mcpUrl = () => `${publicUrl()}/mcp`;
export const secretKey = () => required('SECRET_KEY');
export const sentryDsn = () => process.env.SENTRY_FRONTEND_DSN ?? '';
export const melosVersion = () => process.env.MELOS_VERSION ?? '';
