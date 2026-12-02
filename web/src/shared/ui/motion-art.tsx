import type { CSSProperties, ComponentPropsWithoutRef } from 'react';

import threadSvg from '../assets/home/thread.svg?raw';
import styles from './motion.module.css';

// Inline the local original so CSS can reveal its stroke along the existing path.
const normalizedThread = threadSvg.replace('<path ', '<path pathLength="1" ');

type StarProps = Omit<ComponentPropsWithoutRef<'img'>, 'alt'> & { tone?: 'light' | 'gold' };

export function MotionStar({ className, tone = 'light', ...props }: StarProps) {
  return <img {...props} className={[styles.star, className].filter(Boolean).join(' ')}
    data-motion-star={tone} alt="" aria-hidden="true" />;
}

export function MotionThread({ className }: { className?: string }) {
  return <div className={[styles.thread, className].filter(Boolean).join(' ')}
    aria-hidden="true" dangerouslySetInnerHTML={{ __html: normalizedThread }} />;
}

const flakes = [
  { x: 2, size: 4, seconds: 39, delay: -30, drift: 8, opacity: 0.34 },
  { x: 4, size: 3, seconds: 35, delay: -9, drift: -4, opacity: 0.32 },
  { x: 12, size: 4, seconds: 41, delay: -25, drift: 13, opacity: 0.38 },
  { x: 21, size: 5, seconds: 34, delay: -10, drift: -11, opacity: 0.36 },
  { x: 30, size: 3, seconds: 31, delay: -13, drift: 9, opacity: 0.35 },
  { x: 42, size: 4, seconds: 43, delay: -36, drift: -10, opacity: 0.31 },
  { x: 50, size: 3, seconds: 38, delay: -6, drift: 10, opacity: 0.36 },
  { x: 64, size: 4, seconds: 36, delay: -8, drift: 9, opacity: 0.35 },
  { x: 75, size: 5, seconds: 40, delay: -18, drift: -11, opacity: 0.39 },
  { x: 87, size: 3, seconds: 33, delay: -10, drift: 6, opacity: 0.30 },
  { x: 96, size: 4, seconds: 37, delay: -16, drift: 4, opacity: 0.36 },
  { x: 98, size: 3, seconds: 42, delay: -32, drift: -6, opacity: 0.31 },
];

export function Snow({ className }: { className?: string }) {
  return (
    <div className={[styles.snow, className].filter(Boolean).join(' ')} aria-hidden="true" data-snow="">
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
