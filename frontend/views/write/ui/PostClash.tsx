import type { Post } from '@/entities/post';
import { diffWords } from '@/shared/lib/word-diff';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { DateTime } from '@/shared/ui/data/DateTime';
import styles from './write.module.css';

function Changed({ before, after }: { before: string; after: string }) {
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

export function PostClash({
  before,
  mine,
  other,
  onMine,
  onOther,
  onBoth,
}: {
  before: string;
  mine: string;
  other: Post;
  onMine: () => void;
  onOther: () => void;
  onBoth: () => void;
}) {
  const { version } = other;
  return (
    <section className={styles.clash} aria-label="Two versions of this post">
      <div role="alert">
        <h2 className={styles.clashTitle}>
          This post was also changed somewhere else
        </h2>
        <p className={styles.quiet}>
          Both texts are safe. Pick one, or join them and tidy up.
        </p>
      </div>
      <div className={styles.versions}>
        <article className={styles.card}>
          <h3 className={styles.versionName}>What you wrote here</h3>
          <Changed before={before} after={mine} />
          <PanelButton onClick={onMine}>Use this one</PanelButton>
        </article>
        <article className={styles.card}>
          <h3 className={styles.versionName}>
            The other one
            {version && (
              <>
                , <DateTime value={version.updated_at} relative />
              </>
            )}
          </h3>
          <Changed before={before} after={version?.text ?? ''} />
          <PanelButton onClick={onOther}>Use this one</PanelButton>
        </article>
      </div>
      <PanelButton onClick={onBoth}>Join both and edit</PanelButton>
    </section>
  );
}
