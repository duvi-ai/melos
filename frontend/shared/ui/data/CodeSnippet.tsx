import { CopyButton } from '../action/CopyButton';
import styles from './CodeSnippet.module.css';

export function CodeSnippet({
  code,
  caption,
  label = 'Copy',
}: {
  code: string;
  caption?: string;
  label?: string;
}) {
  return (
    <div className={styles.wrap}>
      <pre className={styles.code}>{code}</pre>
      <CopyButton className={styles.copy} text={code} label={label} />
      {caption && <p className={styles.caption}>{caption}</p>}
    </div>
  );
}
