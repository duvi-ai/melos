'use client';

import type { ComponentProps, MouseEvent } from 'react';
import { Spinner } from '../status/Spinner';
import styles from './Button.module.css';

export type ButtonVariant =
  | 'primary'
  | 'positive'
  | 'secondary'
  | 'quiet'
  | 'danger'
  | 'destructive'
  | 'text';
type ButtonSize = 'default' | 'small' | 'large';

export function Button({
  variant = 'secondary',
  size = 'default',
  block,
  pending,
  disabled,
  className,
  type = 'button',
  onClick,
  children,
  ...props
}: ComponentProps<'button'> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
  block?: boolean;
  pending?: boolean;
}) {
  function press(event: MouseEvent<HTMLButtonElement>) {
    if (pending) event.preventDefault();
    else onClick?.(event);
  }

  return (
    <button
      {...props}
      type={type}
      disabled={disabled}
      onClick={press}
      aria-disabled={pending || undefined}
      aria-busy={pending || undefined}
      className={[
        styles.button,
        styles[variant],
        size !== 'default' && styles[size],
        block && styles.block,
        className,
      ]
        .filter(Boolean)
        .join(' ')}
    >
      {pending ? (
        <>
          <span className={styles.waiting}>{children}</span>
          <span className={styles.spinner}>
            <Spinner />
          </span>
        </>
      ) : (
        children
      )}
    </button>
  );
}
