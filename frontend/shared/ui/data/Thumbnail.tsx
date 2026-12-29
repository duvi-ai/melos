'use client';

import { ImageOff } from 'lucide-react';
import { useState } from 'react';

import styles from './Thumbnail.module.css';

export function Thumbnail({
  src,
  size = 'row',
  className,
}: {
  src: string | null;
  size?: 'row' | 'hero' | 'card';
  className?: string;
}) {
  const [broken, setBroken] = useState<string | null>(null);
  const missing = !src || broken === src;

  return (
    <span
      className={
        className ? `${styles.thumbnail} ${className}` : styles.thumbnail
      }
      data-size={size}
      data-missing={missing || undefined}
    >
      {missing ? (
        <ImageOff aria-label="No photo" />
      ) : (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={src}
          alt=""
          loading="lazy"
          referrerPolicy="no-referrer"
          onError={() => setBroken(src)}
        />
      )}
    </span>
  );
}
