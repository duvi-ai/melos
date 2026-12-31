import { diffWords } from '@/shared/lib/word-diff';
import styles from './WordChanges.module.css';

export function WordChanges({
  before,
  after,
}: {
  before: string;
  after: string;
}) {
  return (
    <span className={styles.changes}>
      {diffWords(before, after).map(({ kind, text }, index) => {
        if (kind === 'added') return <ins key={index}>{text}</ins>;
        if (kind === 'removed') return <del key={index}>{text}</del>;
        return <span key={index}>{text}</span>;
      })}
    </span>
  );
}
