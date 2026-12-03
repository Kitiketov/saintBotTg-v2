import { useState } from 'react';
import type { WaitingRoomScreenProps } from './model/types';


import bird from '../../../../shared/assets/create-room/invite-bird.png';



import star from '../../../../shared/assets/room/bird-star.svg';


import menuGift from '../../../../shared/assets/room/gift-24.svg';


import people from '../../../../shared/assets/room/people-24.svg';

import goldStar from '../../../../shared/assets/rooms/gold-star.svg';


import { ActionButton,dialogTrigger } from '../../../../shared/ui';

import { GameRulesSheet } from '../game-rules-sheet/game-rules-sheet';

import { RoomLayout } from '../../../../entities/room';

import stylesPart1 from '../room-surface.module.css';
import styles from './waiting-room.module.css';


import { RoomTitle } from '../../../../entities/room';

import { RoomRules } from '../../../../entities/room';

import { MenuItem } from '../../../../entities/room';



export function WaitingRoomScreen({ room, onBack, onWishes, onMembers, onLeave, initiallyShowingRules = false }: WaitingRoomScreenProps) {
  const [showRules, setShowRules] = useState(initiallyShowingRules);

  return (
    <RoomLayout backLabel="Мои комнаты" onBack={onBack} onHelp={() => setShowRules(true)}>
      <RoomTitle name={room.name} />
      <div className={styles.waitingArt} aria-hidden="true">
        <img className={styles.bird} src={bird} alt="" />
        <img className={styles.birdStar} src={star} alt="" />
        <img className={styles.birdGold} src={goldStar} alt="" />
      </div>
      <div className={stylesPart1.paper}>
        <section className={styles.waiting}>
          <h2>Ждём жеребьёвку</h2>
          <p>Организатор запустит игру, когда все соберутся. Ты узнаешь, кому дарить подарок, после жеребьёвки.</p>
        </section>
        <RoomRules settings={room.settings} />
        <div className={stylesPart1.menu}>
          {room.capabilities.edit_wishlist && <MenuItem label="Мои пожелания" icon={menuGift} onClick={onWishes} />}
          <MenuItem label="Состав комнаты" icon={people} onClick={onMembers} />
        </div>
      </div>
      {onLeave && (
        <ActionButton variant="text" className={stylesPart1.leave} onClick={dialogTrigger(onLeave)} aria-haspopup="dialog">Покинуть комнату</ActionButton>
      )}
      {showRules && <GameRulesSheet onClose={() => setShowRules(false)} />}
    </RoomLayout>
  );
}
