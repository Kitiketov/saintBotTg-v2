import type { CSSProperties } from 'react';

import styles from './display-title.module.css';
import motion from './motion.module.css';

type DisplayTitleProps = {
  lines: readonly string[];
  caption: string;
  captionSize?: 'regular' | 'small' | 'regularCompact';
  className?: string;
};

export function DisplayTitle({ lines, caption, captionSize = 'regular', className }: DisplayTitleProps) {
  let letterIndex = 0;
  return (
    <div className={className ? `${styles.title} ${className}` : styles.title}>
      <h1 aria-label={lines.join(' ')}>
        {lines.map((line) => (
          <span key={line} aria-hidden="true">
            {Array.from(line, (letter, index) => letter === ' ' ? letter : (
              <span key={index} className={motion.letter}
                style={{ '--letter-index': letterIndex++ } as CSSProperties}>{letter}</span>
            ))}
          </span>
        ))}
      </h1>
      <p data-size={captionSize}>{caption}</p>
    </div>
  );
}
