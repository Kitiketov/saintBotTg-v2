import styles from './display-title.module.css';

type DisplayTitleProps = {
  lines: readonly string[];
  caption: string;
  captionSize?: 'regular' | 'small' | 'regularCompact';
  className?: string;
};

export function DisplayTitle({ lines, caption, captionSize = 'regular', className }: DisplayTitleProps) {
  return (
    <div className={className ? `${styles.title} ${className}` : styles.title}>
      <h1 aria-label={lines.join(' ')}>
        {lines.map((line) => <span key={line}>{line}</span>)}
      </h1>
      <p data-size={captionSize}>{caption}</p>
    </div>
  );
}
