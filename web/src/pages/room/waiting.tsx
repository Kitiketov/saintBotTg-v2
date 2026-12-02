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
import { formatBudget, formatExchangeDate } from '../../shared/lib/room-format';
import { ActionButton } from '../../shared/ui';
import { GameRulesSheet } from './game-rules';
import { RoomLayout } from './screen-layout';
import styles from './room.module.css';

type Room = components['schemas']['RoomDetail'];

export function RoomTitle({ name, invitationCode }: { name: string; invitationCode?: string }) {
  const slot = useRef<HTMLHeadingElement>(null);
  const line = useRef<HTMLSpanElement>(null);
  const words = name.toLocaleUpperCase('ru-RU').trim().split(/\s+/);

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
  }, [name, invitationCode]);

  return (
    <div className={styles.roomHeading}>
      <h1 className={styles.roomTitle} aria-label={name} ref={slot}>
        <span className={styles.titleLine} ref={line}>
          {words.map((word, wordIndex) => (
            <span className={styles.titleWord} key={wordIndex}>
              {word.match(/[А-ЯЁ]+|[^А-ЯЁ]+/g)?.map((part, partIndex) => (
                <span key={partIndex} data-cyrillic={/^[А-ЯЁ]+$/.test(part)}>{part}</span>
              ))}
            </span>
          ))}
        </span>
      </h1>
      {invitationCode && <code className={styles.roomCode} aria-label={`Код приглашения ${invitationCode}`}>{invitationCode}</code>}
    </div>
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
      value: settings.exchange_type === 'together' ? 'Вместе на празднике' : 'Тайное вручение',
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
        <img className={styles.birdStar} src={star} alt="" />
        <img className={styles.birdGold} src={goldStar} alt="" />
      </div>
      <div className={styles.paper}>
        <section className={styles.waiting}>
          <h2>Ждём жеребьёвку</h2>
          <p>Организатор запустит игру, когда все соберутся. Ты узнаешь, кому дарить подарок, после жеребьёвки.</p>
        </section>
        <RoomRules settings={room.settings} />
        <div className={styles.menu}>
          {room.capabilities.edit_wishlist && <MenuItem label="Мои пожелания" icon={menuGift} onClick={onWishes} />}
          <MenuItem label={`Участники · ${room.stats.participants}`} icon={people} onClick={onMembers} />
        </div>
      </div>
      {onLeave && (
        <ActionButton variant="text" className={styles.leave} onClick={onLeave}>Покинуть комнату</ActionButton>
      )}
      {showRules && <GameRulesSheet onClose={() => setShowRules(false)} />}
    </RoomLayout>
  );
}
