import { useState } from 'react';

import { MenuItem, RoomLayout, RoomRules, RoomTitle } from '../../../../entities/room';
import bird from '../../../../shared/assets/create-room/invite-bird.png';
import star from '../../../../shared/assets/room/bird-star.svg';
import menuGift from '../../../../shared/assets/room/gift-24.svg';
import people from '../../../../shared/assets/room/people-24.svg';
import goldStar from '../../../../shared/assets/rooms/gold-star.svg';
import { ActionButton, dialogTrigger } from '../../../../shared/ui';
import { GameRulesSheet } from '../game-rules-sheet/game-rules-sheet';
import surfaceStyles from '../room-surface.module.css';
import type { WaitingRoomScreenProps } from './model/types';
import styles from './waiting-room.module.css';

export function WaitingRoomScreen({
  room,
  onBack,
  onWishes,
  onMembers,
  onLeave,
  initiallyShowingRules = false,
}: WaitingRoomScreenProps) {
  const [showRules, setShowRules] = useState(initiallyShowingRules);

  return (
    <RoomLayout backLabel="Мои комнаты" onBack={onBack} onHelp={() => setShowRules(true)}>
      <RoomTitle name={room.name} />
      <div className={styles.waitingArt} aria-hidden="true">
        <img className={styles.bird} src={bird} alt="" />
        <img className={styles.birdStar} src={star} alt="" />
        <img className={styles.birdGold} src={goldStar} alt="" />
      </div>
      <div className={surfaceStyles.paper}>
        <section className={styles.waiting}>
          <h2>Ждём жеребьёвку</h2>
          <p>
            Организатор запустит игру, когда все соберутся. Ты узнаешь, кому дарить подарок, после
            жеребьёвки.
          </p>
        </section>
        <RoomRules settings={room.settings} />
        <div className={surfaceStyles.menu}>
          {room.capabilities.edit_wishlist && (
            <MenuItem label="Мои пожелания" icon={menuGift} onClick={onWishes} />
          )}
          <MenuItem label="Состав комнаты" icon={people} onClick={onMembers} />
        </div>
      </div>
      {onLeave && (
        <ActionButton
          variant="text"
          className={surfaceStyles.leave}
          onClick={dialogTrigger(onLeave)}
          aria-haspopup="dialog"
        >
          Покинуть комнату
        </ActionButton>
      )}
      {showRules && <GameRulesSheet onClose={() => setShowRules(false)} />}
    </RoomLayout>
  );
}
