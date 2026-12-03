import { useState } from 'react';

import {
  MenuItem,
  RoomLayout,
  RoomProgress,
  RoomRules,
  RoomTitle,
  formatPlayerCount,
} from '../../../../entities/room';
import gift from '../../../../shared/assets/room/gift-24.svg';
import people from '../../../../shared/assets/room/people-24.svg';
import ready from '../../../../shared/assets/room/ready.svg';
import reminder from '../../../../shared/assets/room/reminder.svg';
import { ActionButton, Switch, dialogTrigger } from '../../../../shared/ui';
import { GameRulesSheet } from '../game-rules-sheet/game-rules-sheet';
import { RoomArt } from '../room-art/room-art';
import roomStyles from '../room-surface.module.css';
import type { PlayRoomScreenProps } from './model/types';
import styles from './play-room.module.css';

export function PlayRoomScreen({
  room,
  onBack,
  onInvite,
  onSettings,
  onParticipationChange,
  pending,
  onStart,
  onWishes,
  onMembers,
  onLeave,
  onReveal,
  onReady,
  onReminder,
  onComplete,
}: PlayRoomScreenProps) {
  const [rules, setRules] = useState(false);
  const { assignment, capabilities, stats, status } = room;
  const registering = status === 'registration';
  const canChangeParticipation =
    registering && room.my_membership.role === 'admin' && capabilities.set_participation;
  const ended = status === 'completed' || status === 'cancelled';
  const hasRecipient = assignment && (assignment.revealed || capabilities.reveal_recipient);
  const title = registering
    ? 'Подготовка к игре'
    : status === 'completed'
      ? 'Игра завершена'
      : status === 'cancelled'
        ? 'Игра отменена'
        : 'Игра началась';
  const progress = registering ? stats.wishlists_filled : stats.gifts_ready;

  return (
    <RoomLayout
      className={registering || assignment ? styles.roomFlow : undefined}
      backLabel="Мои комнаты"
      onBack={onBack}
      onHelp={() => setRules(true)}
      onInvite={onInvite}
      onSettings={onSettings}
    >
      <RoomTitle name={room.name} />
      <RoomArt scene={registering ? 'host' : assignment ? 'sealed' : 'observer'} />
      <section
        className={`${roomStyles.paper} ${styles.card}`}
        data-registration={registering}
        data-assignment={Boolean(hasRecipient)}
        data-observer={status === 'active' && !assignment}
      >
        {hasRecipient ? (
          <div className={styles.recipientState}>
            <strong>{title}</strong>
            <h2>{assignment.revealed ? 'Твой получатель' : 'Твой конверт'}</h2>
            {!assignment.revealed && (
              <p>Имя получателя скрыто. Открой конверт, чтобы посмотреть пожелания.</p>
            )}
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
            {!canChangeParticipation && !room.my_membership.participates && !ended && (
              <p>Ты организатор и не участвуешь в обмене.</p>
            )}
          </div>
        )}
        {hasRecipient && status === 'active' && stats.participants > 0 && (
          <div className={styles.progress}>
            <RoomProgress
              value={stats.gifts_ready}
              total={stats.participants}
              registering={false}
            />
          </div>
        )}
        {canChangeParticipation && onParticipationChange && (
          <Switch
            label="Участвую в обмене"
            description="Участие можно изменить до жеребьёвки. Ты остаёшься организатором."
            checked={room.my_membership.participates}
            disabled={pending}
            onChange={onParticipationChange}
          />
        )}
        <RoomRules settings={room.settings} />
        <div className={`${roomStyles.menu} ${styles.menu}`}>
          {capabilities.edit_wishlist && !registering && (
            <MenuItem label="Мои пожелания" icon={gift} onClick={onWishes} />
          )}
          <MenuItem label="Состав комнаты" icon={people} onClick={onMembers} />
          {capabilities.edit_wishlist && registering && (
            <MenuItem label="Мои пожелания" icon={gift} onClick={onWishes} />
          )}
        </div>
        {capabilities.start_draw && (
          <ActionButton onClick={dialogTrigger(onStart)} aria-haspopup="dialog">
            Начать жеребьёвку
          </ActionButton>
        )}
        {!ended &&
          assignment &&
          (capabilities.reveal_recipient || capabilities.mark_gift_ready) && (
            <ActionButton
              variant="text"
              className={styles.ready}
              aria-pressed={assignment.gift_ready}
              disabled={!capabilities.mark_gift_ready}
              onClick={() => onReady(!assignment.gift_ready)}
            >
              <img src={ready} alt="" /> Подарок готов
            </ActionButton>
          )}
        {capabilities.send_reminder && (
          <ActionButton className={styles.reminder} onClick={onReminder}>
            <img src={reminder} alt="" /> Напомнить участникам
          </ActionButton>
        )}
      </section>
      {onLeave && (
        <ActionButton
          variant="text"
          className={roomStyles.leave}
          onClick={dialogTrigger(onLeave)}
          aria-haspopup="dialog"
        >
          Покинуть комнату
        </ActionButton>
      )}
      {capabilities.complete_room && (
        <ActionButton
          variant="text"
          className={roomStyles.leave}
          onClick={dialogTrigger(onComplete)}
          aria-haspopup="dialog"
        >
          Завершить игру
        </ActionButton>
      )}
      {rules && <GameRulesSheet onClose={() => setRules(false)} />}
    </RoomLayout>
  );
}
