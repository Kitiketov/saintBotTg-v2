import type { PropsWithChildren } from 'react';

import spruce from '../assets/home/spruce.svg';
import thread from '../assets/home/thread.svg';
import upperThread from '../assets/season/upper-thread.svg';
import styles from './art-screen.module.css';

type ArtScreenProps = PropsWithChildren<{
  hasUpperThread?: boolean;
  upperThreadArt?: { src: string; width: number; leftPercent: number };
}>;

export function ArtScreen({ children, hasUpperThread = false, upperThreadArt }: ArtScreenProps) {
  return (
    <main className={styles.screen}>
      {(hasUpperThread || upperThreadArt) && (
        <div className={styles.upper} aria-hidden="true">
          <img
            src={upperThreadArt?.src ?? upperThread}
            style={upperThreadArt && {
              width: `${upperThreadArt.width / 426 * 100}%`,
              left: `${upperThreadArt.leftPercent}%`,
            }}
            alt=""
          />
        </div>
      )}
      <div className={styles.footer} aria-hidden="true">
        <img className={styles.thread} src={thread} alt="" />
        <img className={styles.spruce} src={spruce} alt="" />
      </div>
      {children}
    </main>
  );
}
