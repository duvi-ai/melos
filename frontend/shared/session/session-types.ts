export const SESSION_COOKIE = 'melos_session';

export type Session = {
  token: string;
  userId: string;
  expiresAt: number;
};
