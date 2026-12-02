import type { PropsWithChildren } from 'react';

import back from '../../shared/assets/controls/back.svg';
import help from '../../shared/assets/room/help.svg';
import { ArtScreen } from '../../shared/ui';
import styles from './room.module.css';

export function RoomLayout({ backLabel, onBack, onHelp, children, compact }: PropsWithChildren<{
  backLabel: string;
  onBack: () => void;
  onHelp?: () => void;
  compact?: boolean;
}>) {
  return (
    <ArtScreen hasUpperThread>
      <div className={styles.flow} data-compact={compact}>
        <header className={styles.navigation}>
          <button type="button" className={styles.back} onClick={onBack}>
            <img src={back} alt="" /><span>{backLabel}</span>
          </button>
          {onHelp && (
            <button type="button" className={styles.help} onClick={onHelp} aria-label="Правила игры" aria-haspopup="dialog">
              <img src={help} alt="" />
            </button>
          )}
        </header>
        {children}
      </div>
    </ArtScreen>
  );
}
