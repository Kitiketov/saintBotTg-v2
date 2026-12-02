import type { CSSProperties } from 'react';

import threadSvg from '../assets/home/thread.svg?raw';
import styles from './motion.module.css';

// Inline the local original so CSS can reveal its stroke along the existing path.
const normalizedThread = threadSvg.replace('<path ', '<path pathLength="1" ');

export function MotionThread({ className }: { className?: string }) {
  return <div className={[styles.thread, className].filter(Boolean).join(' ')}
    aria-hidden="true" dangerouslySetInnerHTML={{ __html: normalizedThread }} />;
}

const flakes = [
  { x: 4, size: 2, seconds: 17, delay: -3, drift: 12, opacity: 0.24 },
  { x: 14, size: 3, seconds: 23, delay: -9, drift: -9, opacity: 0.26 },
  { x: 23, size: 2, seconds: 15, delay: -10, drift: 7, opacity: 0.18 },
  { x: 32, size: 4, seconds: 21, delay: -15, drift: -11, opacity: 0.15 },
  { x: 39, size: 2, seconds: 18, delay: -4, drift: 10, opacity: 0.28 },
  { x: 52, size: 3, seconds: 14, delay: -12, drift: 8, opacity: 0.18 },
  { x: 63, size: 2, seconds: 19, delay: -6, drift: -9, opacity: 0.22 },
  { x: 72, size: 4, seconds: 24, delay: -8, drift: 10, opacity: 0.16 },
  { x: 83, size: 2, seconds: 20, delay: -13, drift: 6, opacity: 0.25 },
  { x: 92, size: 3, seconds: 16, delay: -2, drift: -12, opacity: 0.23 },
];

export function Snow() {
  return (
    <div className={styles.snow} aria-hidden="true" data-snow="">
      {flakes.map(({ x, size, seconds, delay, drift, opacity }) => (
        <span key={x} className={styles.flake} style={{
          '--snow-x': `${x}%`,
          '--snow-size': `${size}px`,
          '--snow-duration': `${seconds}s`,
          '--snow-delay': `${delay}s`,
          '--snow-drift': `${drift}px`,
          '--snow-opacity': opacity,
        } as CSSProperties} />
      ))}
    </div>
  );
}
