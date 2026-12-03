import back from '../../../../shared/assets/controls/back.svg';
import help from '../../../../shared/assets/room/help.svg';
import invite from '../../../../shared/assets/room/invite.svg';
import settings from '../../../../shared/assets/room/settings.svg';
import { ArtScreen, dialogTrigger } from '../../../../shared/ui';
import { RoomFlow } from '../room-flow/room-flow';
import type { RoomLayoutProps } from './model/types';
import styles from './room-layout.module.css';

export function RoomLayout({
  backLabel,
  onBack,
  onHelp,
  onInvite,
  onSettings,
  children,
  compact,
  className,
  upperThreadArt,
}: RoomLayoutProps) {
  return (
    <ArtScreen hasUpperThread upperThreadArt={upperThreadArt}>
      <RoomFlow className={className} compact={compact}>
        <header className={styles.navigation}>
          <button type="button" className={styles.back} onClick={onBack}>
            <img src={back} alt="" />
            <span>{backLabel}</span>
          </button>
          {(onInvite || onSettings || onHelp) && (
            <div className={styles.headerActions}>
              {onInvite && (
                <button
                  type="button"
                  className={styles.help}
                  onClick={onInvite}
                  aria-label="Приглашение"
                >
                  <img src={invite} alt="" />
                </button>
              )}
              {onSettings && (
                <button
                  type="button"
                  className={styles.help}
                  onClick={onSettings}
                  aria-label="Настройки комнаты"
                >
                  <img src={settings} alt="" />
                </button>
              )}
              {onHelp && (
                <button
                  type="button"
                  className={styles.help}
                  onClick={dialogTrigger(onHelp)}
                  aria-label="Правила игры"
                  aria-haspopup="dialog"
                >
                  <img src={help} alt="" />
                </button>
              )}
            </div>
          )}
        </header>
        {children}
      </RoomFlow>
    </ArtScreen>
  );
}
