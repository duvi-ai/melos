'use client';

import { signOut } from '@/features/auth';
import { Button } from '@/shared/ui/action/Button';

export function SignOutButton() {
  return (
    <Button variant="quiet" size="small" onClick={() => void signOut()}>
      Sign out
    </Button>
  );
}
