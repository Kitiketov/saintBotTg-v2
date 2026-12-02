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
  { x: 4, size: 4, seconds: 17, delay: -3, drift: 12, opacity: 0.63 },
  { x: 10, size: 5, seconds: 20, delay: -15, drift: -6, opacity: 0.53 },
  { x: 16, size: 6, seconds: 23, delay: -9, drift: -9, opacity: 0.68 },
  { x: 23, size: 4, seconds: 15, delay: -10, drift: 7, opacity: 0.51 },
  { x: 32, size: 5, seconds: 21, delay: -15, drift: -11, opacity: 0.55 },
  { x: 39, size: 3, seconds: 18, delay: -4, drift: 10, opacity: 0.72 },
  { x: 45, size: 4, seconds: 22, delay: -14, drift: 10, opacity: 0.58 },
  { x: 52, size: 5, seconds: 14, delay: -12, drift: 8, opacity: 0.59 },
  { x: 59, size: 3, seconds: 16, delay: -10, drift: -11, opacity: 0.56 },
  { x: 65, size: 6, seconds: 19, delay: -6, drift: -9, opacity: 0.66 },
  { x: 73, size: 4, seconds: 24, delay: -8, drift: 10, opacity: 0.54 },
  { x: 81, size: 5, seconds: 20, delay: -13, drift: 6, opacity: 0.64 },
  { x: 88, size: 3, seconds: 18, delay: -15, drift: -10, opacity: 0.59 },
  { x: 94, size: 4, seconds: 16, delay: -2, drift: -12, opacity: 0.61 },
];

const upperFlakes = flakes.filter((_, index) => index % 2 === 0);

export function Snow({ className, sparse = false }: { className?: string; sparse?: boolean }) {
  const particles = sparse ? upperFlakes : flakes;
  return (
    <div className={[styles.snow, className].filter(Boolean).join(' ')} aria-hidden="true" data-snow="">
      {particles.map(({ x, size, seconds, delay, drift, opacity }) => (
        <span key={x} className={styles.flake} style={{
          '--snow-x': `${x}%`,
          '--snow-size': `${size}px`,
          '--snow-duration': `${seconds}s`,
          '--snow-delay': `${sparse ? delay - seconds / 4 : delay}s`,
          '--snow-drift': `${drift}px`,
          '--snow-opacity': opacity,
        } as CSSProperties} />
      ))}
    </div>
  );
}
