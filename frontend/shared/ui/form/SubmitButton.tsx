'use client';

import { Button } from '../action/Button';

export function SubmitButton({
  pending,
  children,
}: {
  pending: boolean;
  children: string;
}) {
  return (
    <Button
      variant="primary"
      size="large"
      block
      type="submit"
      pending={pending}
    >
      {children}
    </Button>
  );
}
