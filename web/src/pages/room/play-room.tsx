import { useState } from 'react';

import type { components } from '../../shared/api';
import gift from '../../shared/assets/room/gift-24.svg';
import people from '../../shared/assets/room/people-24.svg';
import ready from '../../shared/assets/room/ready.svg';
import reminder from '../../shared/assets/room/reminder.svg';
import { formatPlayerCount } from '../../shared/lib/room-format';
import { ActionButton, ArtScreen, Switch, dialogTrigger } from '../../shared/ui';
import { GameRulesSheet } from './game-rules';
import { GiftCard } from './gift-card';
import { RoomArt } from './room-art';
import { RoomLayout } from './screen-layout';
import { TelegramProfileLink } from './telegram-profile-link';
import { MenuItem, RoomRules, RoomTitle } from './waiting';
import styles from './play-room.module.css';
import roomStyles from './room.module.css';

type Room = components['schemas']['RoomDetail'];
type Recipient = components['schemas']['RevealedAssignment'];

function RoomProgress({ value, total, registering }: { value: number; total: number; registering: boolean }) {
  if (total === 0) return null;

  return (
    <>
      <p>{value} из {total} {registering ? 'заполнили пожелания' : 'подготовили подарки'}</p>
      <progress aria-label={registering ? 'Пожелания заполнены' : 'Подарки готовы'} value={value} max={total} />
    </>
  );
}

export function PlayRoomScreen({ room, onBack, onInvite, onSettings, onParticipationChange, pending, onStart, onWishes, onMembers, onLeave, onReveal, onReady, onReminder, onComplete }: {
  room: Room;
  onBack: () => void;
  onInvite?: () => void;
  onSettings?: () => void;
  onParticipationChange?: (participates: boolean) => void;
  pending?: boolean;
  onStart: () => void;
  onWishes: () => void;
  onMembers: () => void;
  onLeave?: () => void;
  onReveal: () => void;
  onReady: (ready: boolean) => void;
  onReminder: () => void;
  onComplete: () => void;
}) {
  const [rules, setRules] = useState(false);
  const { assignment, capabilities, stats, status } = room;
  const registering = status === 'registration';
  const canChangeParticipation = registering && room.my_membership.role === 'admin' && capabilities.set_participation;
  const ended = status === 'completed' || status === 'cancelled';
  const hasRecipient = assignment && (assignment.revealed || capabilities.reveal_recipient);
  const title = registering ? 'Подготовка к игре' : status === 'completed' ? 'Игра завершена' : status === 'cancelled' ? 'Игра отменена' : 'Игра началась';
  const progress = registering ? stats.wishlists_filled : stats.gifts_ready;

  return (
    <RoomLayout className={registering || assignment ? styles.roomFlow : undefined} backLabel="Мои комнаты" onBack={onBack} onHelp={() => setRules(true)}
      onInvite={onInvite} onSettings={onSettings}>
      <RoomTitle name={room.name} />
      <RoomArt scene={registering ? 'host' : assignment ? 'sealed' : 'observer'} />
      <section className={`${roomStyles.paper} ${styles.card}`}
        data-registration={registering} data-assignment={Boolean(hasRecipient)}
        data-observer={status === 'active' && !assignment}>
        {hasRecipient ? (
          <div className={styles.recipientState}>
            <strong>{title}</strong>
            <h2>{assignment.revealed ? 'Твой получатель' : 'Твой конверт'}</h2>
            {!assignment.revealed && <p>Имя получателя скрыто. Открой конверт, чтобы посмотреть пожелания.</p>}
            <ActionButton className={styles.shortPrimary} onClick={onReveal}>
              {assignment.revealed ? 'Посмотреть пожелания' : 'Открыть конверт'}
            </ActionButton>
          </div>
        ) : (
          <div className={styles.progress}>
            <h2>{title}</h2>
            <strong>{formatPlayerCount(stats.participants)}</strong>
            {registering && !capabilities.start_draw && stats.participants < 2 && (
              <p>Для жеребьёвки нужно хотя бы 2 игрока.</p>
            )}
            <RoomProgress value={progress} total={stats.participants} registering={registering} />
            {!canChangeParticipation && !room.my_membership.participates && !ended && <p>Ты организатор и не участвуешь в обмене.</p>}
          </div>
        )}
        {hasRecipient && status === 'active' && stats.participants > 0 && (
          <div className={styles.progress}>
            <RoomProgress value={stats.gifts_ready} total={stats.participants} registering={false} />
          </div>
        )}
        {canChangeParticipation && onParticipationChange && (
          <Switch label="Участвую в обмене"
            description="Участие можно изменить до жеребьёвки. Ты остаёшься организатором."
            checked={room.my_membership.participates} disabled={pending} onChange={onParticipationChange} />
        )}
        <RoomRules settings={room.settings} />
        <div className={`${roomStyles.menu} ${styles.menu}`}>
          {capabilities.edit_wishlist && !registering && <MenuItem label="Мои пожелания" icon={gift} onClick={onWishes} />}
          <MenuItem label="Состав комнаты" icon={people} onClick={onMembers} />
          {capabilities.edit_wishlist && registering && <MenuItem label="Мои пожелания" icon={gift} onClick={onWishes} />}
        </div>
        {capabilities.start_draw && <ActionButton onClick={dialogTrigger(onStart)} aria-haspopup="dialog">Начать жеребьёвку</ActionButton>}
        {!ended && assignment && (capabilities.reveal_recipient || capabilities.mark_gift_ready) && (
          <ActionButton variant="text" className={styles.ready} aria-pressed={assignment.gift_ready}
            disabled={!capabilities.mark_gift_ready} onClick={() => onReady(!assignment.gift_ready)}>
            <img src={ready} alt="" /> Подарок готов
          </ActionButton>
        )}
        {capabilities.send_reminder && (
          <ActionButton className={styles.reminder} onClick={onReminder}><img src={reminder} alt="" /> Напомнить участникам</ActionButton>
        )}
      </section>
      {onLeave && <ActionButton variant="text" className={roomStyles.leave} onClick={dialogTrigger(onLeave)} aria-haspopup="dialog">Покинуть комнату</ActionButton>}
      {capabilities.complete_room && <ActionButton variant="text" className={roomStyles.leave} onClick={dialogTrigger(onComplete)} aria-haspopup="dialog">Завершить игру</ActionButton>}
      {rules && <GameRulesSheet onClose={() => setRules(false)} />}
    </RoomLayout>
  );
}

export function DrawCelebration({ roomName, onOpen, onLater }: { roomName: string; onOpen: () => void; onLater: () => void }) {
  return (
    <ArtScreen hasUpperThread>
      <div className={`${roomStyles.flow} ${styles.celebration}`}>
        <header className={styles.celebrationTitle}>
          <p>{roomName}</p>
          <h1 aria-label="Ты теперь Санта"><span>ТЫ ТЕПЕРЬ</span><span>САНТА</span></h1>
        </header>
        <RoomArt scene="draw" />
        <section className={`${roomStyles.paper} ${styles.celebrationCard}`}>
          <p>Жеребьёвка прошла! Открой конверт и узнай, кому дарить подарок.</p>
          <ActionButton onClick={onOpen}>Открыть конверт</ActionButton>
          <ActionButton variant="text" onClick={onLater}>Посмотреть позже</ActionButton>
        </section>
      </div>
    </ArtScreen>
  );
}

export function RecipientScreen({ room, data, telegramUsername, onBack }: {
  room: Room;
  data: Recipient;
  telegramUsername?: string;
  onBack: () => void;
}) {
  const username = telegramUsername ?? data.recipient_telegram_username;
  return (
    <RoomLayout compact backLabel={room.name} onBack={onBack}>
      <header className={styles.recipientTitle}>
        <h1><span>ТЫ ДАРИШЬ</span><strong>{data.recipient.display_name}</strong></h1>
        {username && <TelegramProfileLink username={username} className={styles.recipientProfile} />}
      </header>
      <RoomArt scene="recipient" />
      <section className={`${roomStyles.paper} ${styles.recipientCard} ${roomStyles.items}`}>
        <RoomRules settings={room.settings} brief />
        {data.wishlist.comment && <div><h2>Комментарий для Санты</h2><p>{data.wishlist.comment}</p></div>}
        {data.wishlist.items.length > 0 ? (
          <>
            <h2>Желаемые подарки</h2>
            {data.wishlist.items.map((item) => <GiftCard key={item.id} item={item} />)}
          </>
        ) : !data.wishlist.comment && <p>Получатель пока не оставил пожеланий.</p>}
      </section>
    </RoomLayout>
  );
}
