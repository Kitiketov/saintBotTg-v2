import type { PropsWithChildren } from 'react';

import spruce from '../assets/home/spruce.svg';
import thread from '../assets/home/thread.svg';
import upperThread from '../assets/season/upper-thread.svg';
import styles from './art-screen.module.css';

type ArtScreenProps = PropsWithChildren<{
  hasUpperThread?: boolean;
}>;

export function ArtScreen({ children, hasUpperThread = false }: ArtScreenProps) {
  return (
    <main className={styles.screen}>
      {hasUpperThread && (
        <div className={styles.upper} aria-hidden="true">
          <img src={upperThread} alt="" />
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
