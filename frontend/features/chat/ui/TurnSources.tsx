import styles from './thread.module.css';

const PAGE =
  '<meta name="color-scheme" content="light dark"><base target="_blank">';

export function TurnSources({
  sources,
  suggestions,
}: {
  sources: { url: string; title: string }[];
  suggestions: string[];
}) {
  return (
    <>
      {sources.length > 0 && (
        <ul className={styles.sources} aria-label="Sources">
          {sources.map(({ url, title }) => (
            <li key={url}>
              <a href={url} target="_blank" rel="noopener noreferrer">
                {title}
              </a>
            </li>
          ))}
        </ul>
      )}
      {suggestions.map((html, index) => (
        <iframe
          key={index}
          className={styles.suggestions}
          title="Search on Google"
          sandbox="allow-popups allow-popups-to-escape-sandbox"
          srcDoc={`${PAGE}${html}`}
        />
      ))}
    </>
  );
}
