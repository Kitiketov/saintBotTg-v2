import { RoomFlow } from '../../../../entities/room';
import { ActionButton, ArtScreen } from '../../../../shared/ui';
import { RoomArt } from '../room-art/room-art';
import roomStyles from '../room-surface.module.css';
import styles from './draw-celebration.module.css';
import type { DrawCelebrationProps } from './model/types';

export function DrawCelebration({ roomName, onOpen, onLater }: DrawCelebrationProps) {
  return (
    <ArtScreen hasUpperThread>
      <RoomFlow className={styles.celebration}>
        <header className={styles.celebrationTitle}>
          <p>{roomName}</p>
          <h1 aria-label="Ты теперь Санта">
            <span>ТЫ ТЕПЕРЬ</span>
            <span>САНТА</span>
          </h1>
        </header>
        <RoomArt scene="draw" />
        <section className={`${roomStyles.paper} ${styles.celebrationCard}`}>
          <p>Жеребьёвка прошла! Открой конверт и узнай, кому дарить подарок.</p>
          <ActionButton onClick={onOpen}>Открыть конверт</ActionButton>
          <ActionButton variant="text" onClick={onLater}>
            Посмотреть позже
          </ActionButton>
        </section>
      </RoomFlow>
    </ArtScreen>
  );
}
