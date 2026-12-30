import Link from 'next/link';

import styles from './thread.module.css';

export function ActionCard({
  title,
  text,
  href,
}: {
  title: string;
  text: string;
  href: string;
}) {
  return (
    <Link className={styles.action} href={href}>
      <strong>{title}</strong>
      {text}
    </Link>
  );
}
