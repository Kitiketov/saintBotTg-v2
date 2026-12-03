import { useLayoutEffect, useRef } from 'react';

import type { RoomTitleProps } from './model/types';
import styles from './room-title.module.css';

export function RoomTitle({ name }: RoomTitleProps) {
  const slot = useRef<HTMLHeadingElement>(null);
  const line = useRef<HTMLSpanElement>(null);
  const tag = name.toLocaleUpperCase('ru-RU').trim().replace(/\s+/g, '_');

  useLayoutEffect(() => {
    const heading = slot.current;
    const text = line.current;
    if (!heading || !text) {
      return;
    }
    const fit = () => {
      if (text.offsetWidth) {
        text.style.setProperty(
          '--room-title-scale',
          String(Math.min(1, heading.clientWidth / text.offsetWidth)),
        );
      }
    };
    const observer = new ResizeObserver(fit);
    observer.observe(heading);
    observer.observe(text);
    fit();
    return () => observer.disconnect();
  }, [name]);

  return (
    <h1 className={styles.roomTitle} aria-label={`Комната ${name}`} ref={slot}>
      <span className={styles.titleLine} ref={line}>
        <span className={styles.titlePrefix}>КОМНАТА</span>
        <span className={styles.titleTag}>#{tag}</span>
      </span>
    </h1>
  );
}
