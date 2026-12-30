'use client';

import { useEffect } from 'react';

import { clearEndedSession } from '../server';

export function SessionExpired() {
  useEffect(() => {
    void clearEndedSession(window.location.pathname + window.location.search);
  }, []);

  return null;
}
