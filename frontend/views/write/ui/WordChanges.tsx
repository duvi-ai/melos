import { diffWords } from '@/shared/lib/word-diff';
import styles from './write.module.css';

export function WordChanges({
  before,
  after,
}: {
  before: string;
  after: string;
}) {
  return (
    <p className={styles.text}>
      {diffWords(before, after).map(({ kind, text }, index) => {
        if (kind === 'added') return <ins key={index}>{text}</ins>;
        if (kind === 'removed') return <del key={index}>{text}</del>;
        return <span key={index}>{text}</span>;
      })}
    </p>
  );
}
