import { X } from 'lucide-react';

import styles from './FilterTags.module.css';

export type FilterTag = { name: string; label: string };

export function FilterTags({
  tags,
  onRemove,
}: {
  tags: FilterTag[];
  onRemove: (name: string) => void;
}) {
  if (tags.length === 0) return null;

  return (
    <div className={styles.tags}>
      {tags.map(({ name, label }) => (
        <button
          key={name}
          type="button"
          className={styles.tag}
          aria-label={`Remove filter ${label}`}
          onClick={() => onRemove(name)}
        >
          <span className={styles.label}>{label}</span>
          <X aria-hidden="true" />
        </button>
      ))}
    </div>
  );
}
