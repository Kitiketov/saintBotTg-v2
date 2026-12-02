import { useEffect, useState } from 'react';
import type { PropsWithChildren } from 'react';

import spruce from '../assets/home/spruce.svg';
import thread from '../assets/home/thread.svg';
import upperThread from '../assets/season/upper-thread.svg';
import { bindAppActivity } from '../platform';
import { MotionThread, Snow } from './motion-art';
import styles from './art-screen.module.css';

type ArtScreenProps = PropsWithChildren<{
  hasUpperThread?: boolean;
  upperThreadArt?: { src: string; width: number; leftPercent: number };
  animateThread?: boolean;
  staticMotion?: boolean;
}>;

export function ArtScreen({
  children, hasUpperThread = false, upperThreadArt, animateThread,
  staticMotion = new URLSearchParams(location.search).get('motion') === 'off',
}: ArtScreenProps) {
  const [active, setActive] = useState(() => !document.hidden);
  useEffect(() => {
    if (!staticMotion) return bindAppActivity(setActive);
  }, [staticMotion]);

  return (
    <main className={styles.screen} data-motion={staticMotion ? 'off' : undefined}
      data-decorations={active ? undefined : 'paused'}>
      {!staticMotion && <Snow className={styles.backgroundSnow} />}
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
        {animateThread
          ? <MotionThread className={styles.thread} />
          : <img className={styles.thread} src={thread} alt="" />}
        <img className={styles.spruce} src={spruce} alt="" />
      </div>
      {children}
    </main>
  );
}
