import { useEffect, useId, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';

import type { components } from '../../shared/api';
import back from '../../shared/assets/controls/back.svg';
import gifts from '../../shared/assets/home/winter-gifts.png';
import goldStar from '../../shared/assets/rooms/gold-star.svg';
import arrow from '../../shared/assets/rooms/row-arrow.svg';
import star from '../../shared/assets/rooms/star.svg';
import { formatParticipantCount } from '../../shared/lib/room-format';
import { ActionButton, ActionLink, ArtScreen, BottomSheet, MotionStar, motionStyles as motion } from '../../shared/ui';
import styles from './rooms.module.css';

type Room = components['schemas']['RoomSummary'];
export type RoomListEntry = { room: Room; participantCount?: number; invitationCode?: string };

type RoomsTab = 'active' | 'history';

type RoomsScreenProps = {
  entries: readonly RoomListEntry[];
  initialTab?: RoomsTab;
  initiallyAdding?: boolean;
  documentNavigation?: boolean;
  onOpenRoom: (room: Room) => void;
};

const tabs = [
  { id: 'active', label: 'Активные' },
  { id: 'history', label: 'История' },
] as const;

const statuses: Record<Room['status'], string> = {
  registration: 'Ждём жеребьёвку',
  active: 'Игра началась',
  completed: 'Игра завершена',
  cancelled: 'Игра отменена',
};

function RoomRow({ entry, onOpenRoom }: { entry: RoomListEntry; onOpenRoom: (room: Room) => void }) {
  const { room, participantCount, invitationCode } = entry;
  const role = room.my_membership.role === 'admin' ? 'Организатор' : 'Участник';
  const meta = participantCount === undefined
    ? role
    : `${role} · ${formatParticipantCount(participantCount)}`;

  return (
    <li>
      <button className={styles.row} type="button" onClick={() => onOpenRoom(room)}>
        <span className={styles.rowText}>
          <strong>{room.name}</strong>
          <span className={styles.rowStatus}>
            {statuses[room.status]}
            {invitationCode && (
              <small className={styles.invitationCode}>
                <span className={styles.codeLabel}>Код </span>{invitationCode}
              </small>
            )}
          </span>
          <small>{meta}</small>
        </span>
        <img src={arrow} alt="" />
      </button>
    </li>
  );
}

export function RoomsScreen({ entries, initialTab = 'active', initiallyAdding = false, documentNavigation, onOpenRoom }: RoomsScreenProps) {
  const [tab, selectTab] = useState(initialTab);
  const dialog = useRef<HTMLDialogElement>(null);
  const dialogTitle = useRef<HTMLHeadingElement>(null);
  const id = useId();

  useEffect(() => {
    if (initiallyAdding && dialog.current && !dialog.current.open) {
      dialog.current.showModal();
      dialogTitle.current?.focus();
    }
  }, [initiallyAdding]);

  function openSheet() {
    dialog.current?.showModal();
    dialogTitle.current?.focus();
  }

  function moveBetweenTabs(event: KeyboardEvent<HTMLButtonElement>) {
    let next: RoomsTab;
    if (event.key === 'Home') next = 'active';
    else if (event.key === 'End') next = 'history';
    else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') next = tab === 'active' ? 'history' : 'active';
    else return;

    event.preventDefault();
    selectTab(next);
    event.currentTarget.parentElement?.querySelector<HTMLButtonElement>(`[data-tab="${next}"]`)?.focus();
  }

  const visibleRooms = entries.filter(({ room }) => {
    const isActive = room.status === 'registration' || room.status === 'active';
    return tab === 'active' ? isActive : !isActive;
  });

  return (
    <ArtScreen hasUpperThread>
      <div className={styles.flow}>
        <header className={styles.navigation}>
          <a className={styles.back} href="/"><img src={back} alt="" /><span>На главную</span></a>
          <button type="button" className={styles.add} onClick={openSheet} aria-haspopup="dialog">
            <span aria-hidden="true">+</span><span>Добавить</span>
          </button>
        </header>
        <div className={styles.heading}>
          <h1 className={motion.title}>МОИ КОМНАТЫ</h1>
          <p>Выбери комнату, чтобы продолжить игру</p>
        </div>
        <div className={styles.art} aria-hidden="true">
          <img className={styles.gifts} src={gifts} alt="" />
          <MotionStar className={styles.star} src={star} />
          <MotionStar className={styles.goldStar} src={goldStar} tone="gold" />
        </div>
        <section className={styles.card}>
          <div className={styles.tabs} role="tablist" aria-label="Список комнат">
            {tabs.map(({ id: value, label }) => (
              <button
                key={value}
                id={`${id}-${value}`}
                data-tab={value}
                type="button"
                role="tab"
                aria-selected={tab === value}
                aria-controls={`${id}-list`}
                tabIndex={tab === value ? 0 : -1}
                onClick={() => selectTab(value)}
                onKeyDown={moveBetweenTabs}
              >
                <span>{label}</span>
              </button>
            ))}
          </div>
          <div className={styles.panel} id={`${id}-list`} role="tabpanel" aria-labelledby={`${id}-${tab}`}>
            {visibleRooms.length > 0 ? (
              <ul className={styles.list}>
                {visibleRooms.map((entry) => <RoomRow key={entry.room.id} entry={entry} onOpenRoom={onOpenRoom} />)}
              </ul>
            ) : <p className={styles.note}>{tab === 'active' ? 'Активных комнат пока нет.' : 'История пока пуста.'}</p>}
            {tab === 'history' && <p className={styles.note}>Здесь сохраняются завершённые игры.</p>}
          </div>
        </section>
      </div>
      <BottomSheet title="Новая комната" titleRef={dialogTitle} dialogRef={dialog}>
        <p className={styles.sheetDescription}>Создай свою игру или вступи по приглашению.</p>
        <ActionLink className={styles.createAction} to="/rooms/new" reloadDocument={documentNavigation}>Создать комнату</ActionLink>
        <ActionLink variant="homeSecondary" to="/rooms/join" reloadDocument={documentNavigation}>ПРИСОЕДИНИТЬСЯ</ActionLink>
        <ActionButton variant="text" onClick={() => dialog.current?.close()}>Отмена</ActionButton>
      </BottomSheet>
    </ArtScreen>
  );
}
