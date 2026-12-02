import styles from './display-title.module.css';

type DisplayTitleProps = {
  lines: readonly string[];
  caption: string;
  captionSize?: 'regular' | 'small' | 'regularCompact';
};

export function DisplayTitle({ lines, caption, captionSize = 'regular' }: DisplayTitleProps) {
  return (
    <div className={styles.title}>
      <h1 aria-label={lines.join(' ')}>
        {lines.map((line) => <span key={line}>{line}</span>)}
      </h1>
      <p data-size={captionSize}>{caption}</p>
    </div>
  );
}
