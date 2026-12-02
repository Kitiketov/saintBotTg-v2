import { useLayoutEffect, useRef, useState } from 'react';

import type { components } from '../../shared/api';
import bird from '../../shared/assets/create-room/invite-bird.png';
import date from '../../shared/assets/controls/date.svg';
import coins from '../../shared/assets/controls/coins.svg';
import star from '../../shared/assets/room/bird-star.svg';
import forward from '../../shared/assets/room/forward.svg';
import menuGift from '../../shared/assets/room/gift-24.svg';
import gift from '../../shared/assets/room/gift-32.svg';
import people from '../../shared/assets/room/people-24.svg';
import goldStar from '../../shared/assets/rooms/gold-star.svg';
import { exchangeTypeLabels, formatBudget, formatExchangeDate } from '../../shared/lib/room-format';
import { ActionButton, MotionStar, motionStyles as motion } from '../../shared/ui';
import { GameRulesSheet } from './game-rules';
import { RoomLayout } from './screen-layout';
import styles from './room.module.css';

type Room = components['schemas']['RoomDetail'];

export function RoomTitle({ name }: { name: string }) {
  const slot = useRef<HTMLHeadingElement>(null);
  const line = useRef<HTMLSpanElement>(null);
  const tag = name.toLocaleUpperCase('ru-RU').trim().replace(/\s+/g, '_');

  useLayoutEffect(() => {
    const heading = slot.current;
    const text = line.current;
    if (!heading || !text) return;
    const fit = () => {
      if (text.offsetWidth) text.style.setProperty('--room-title-scale', String(Math.min(1, heading.clientWidth / text.offsetWidth)));
    };
    const observer = new ResizeObserver(fit);
    observer.observe(heading);
    observer.observe(text);
    fit();
    return () => observer.disconnect();
  }, [name]);

  return (
    <h1 className={`${styles.roomTitle} ${motion.title}`} aria-label={`Комната ${name}`} ref={slot}>
      <span className={styles.titleLine} ref={line}>
        <span className={styles.titlePrefix}>КОМНАТА</span>
        <span className={styles.titleTag}>#{tag}</span>
      </span>
    </h1>
  );
}

export function RoomRules({ settings, brief = false }: { settings: Room['settings']; brief?: boolean }) {
  const budget = formatBudget(settings);
  const eventDate = settings.exchange_date;
  const rows = [
    { icon: coins, label: brief ? 'Бюджет' : 'Стоимость подарка', value: budget },
    { icon: date, label: 'Дата обмена', value: eventDate ? formatExchangeDate(eventDate) : null },
    {
      icon: gift,
      label: 'Способ вручения',
      value: exchangeTypeLabels[settings.exchange_type],
    },
  ];
  return (
    <dl className={styles.rules}>
      {(brief ? rows.slice(0, 2) : rows).filter(({ value }) => value !== null).map(({ icon, label, value }) => (
        <div className={styles.rule} key={label}>
          <img src={icon} alt="" />
          <div><dt>{label}</dt><dd>{value}</dd></div>
        </div>
      ))}
    </dl>
  );
}

export function MenuItem({ label, icon, onClick }: { label: string; icon: string; onClick: () => void }) {
  return (
    <button className={styles.menuItem} type="button" onClick={onClick}>
      <img src={icon} alt="" />
      <span>{label}</span>
      <img src={forward} alt="" />
    </button>
  );
}

export function WaitingRoomScreen({ room, onBack, onWishes, onMembers, onLeave, initiallyShowingRules = false }: {
  room: Room;
  onBack: () => void;
  onWishes: () => void;
  onMembers: () => void;
  onLeave?: () => void;
  initiallyShowingRules?: boolean;
}) {
  const [showRules, setShowRules] = useState(initiallyShowingRules);

  return (
    <RoomLayout backLabel="Мои комнаты" onBack={onBack} onHelp={() => setShowRules(true)}>
      <RoomTitle name={room.name} />
      <div className={styles.waitingArt} aria-hidden="true">
        <img className={styles.bird} src={bird} alt="" />
        <MotionStar className={styles.birdStar} src={star} />
        <MotionStar className={styles.birdGold} src={goldStar} tone="gold" />
      </div>
      <div className={styles.paper}>
        <section className={styles.waiting}>
          <h2>Ждём жеребьёвку</h2>
          <p>Организатор запустит игру, когда все соберутся. Ты узнаешь, кому дарить подарок, после жеребьёвки.</p>
        </section>
        <RoomRules settings={room.settings} />
        <div className={styles.menu}>
          {room.capabilities.edit_wishlist && <MenuItem label="Мои пожелания" icon={menuGift} onClick={onWishes} />}
          <MenuItem label="Состав комнаты" icon={people} onClick={onMembers} />
        </div>
      </div>
      {onLeave && (
        <ActionButton variant="text" className={styles.leave} onClick={onLeave}>Покинуть комнату</ActionButton>
      )}
      {showRules && <GameRulesSheet onClose={() => setShowRules(false)} />}
    </RoomLayout>
  );
}
