import type { KeyboardEvent, MouseEvent } from 'react';
import { useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router';

import { RoomRow } from '../../../../entities/room';
import type { RoomScope } from '../../../../entities/room';
import back from '../../../../shared/assets/controls/back.svg';
import gifts from '../../../../shared/assets/home/winter-gifts.png';
import goldStar from '../../../../shared/assets/rooms/gold-star.svg';
import star from '../../../../shared/assets/rooms/star.svg';
import { ActionButton, ActionLink, ArtScreen, BottomSheet } from '../../../../shared/ui';
import type { RoomsScreenProps } from './model/types';
import styles from './rooms-screen.module.css';

const tabs = [
  { id: 'active', label: 'Активные' },
  { id: 'history', label: 'История' },
] as const;

export function RoomsScreen({
  entries,
  initialTab = 'active',
  initiallyAdding = false,
  documentNavigation,
  onOpenRoom,
  onTabChange,
  onRoomVisible,
  onLoadMore,
  listStatus,
}: RoomsScreenProps) {
  const [tab, selectTab] = useState(initialTab);
  const dialog = useRef<HTMLDialogElement>(null);
  const dialogTitle = useRef<HTMLHeadingElement>(null);
  const listEnd = useRef<HTMLDivElement>(null);
  const id = useId();

  useEffect(() => {
    if (initiallyAdding && dialog.current && !dialog.current.open) {
      dialog.current.showModal();
      dialogTitle.current?.focus();
    }
  }, [initiallyAdding]);

  useEffect(() => {
    if (!listEnd.current || !onLoadMore) {
      return;
    }
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting) {
          onLoadMore();
        }
      },
      { rootMargin: '120px' },
    );
    observer.observe(listEnd.current);
    return () => observer.disconnect();
  }, [onLoadMore]);

  function chooseTab(next: RoomScope) {
    selectTab(next);
    onTabChange?.(next);
  }

  function openSheet(event: MouseEvent<HTMLButtonElement>) {
    event.currentTarget.focus({ preventScroll: true });
    dialog.current?.showModal();
    dialogTitle.current?.focus();
  }

  function moveBetweenTabs(event: KeyboardEvent<HTMLButtonElement>) {
    let next: RoomScope;
    if (event.key === 'Home') {
      next = 'active';
    } else if (event.key === 'End') {
      next = 'history';
    } else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      next = tab === 'active' ? 'history' : 'active';
    } else {
      return;
    }

    event.preventDefault();
    chooseTab(next);
    event.currentTarget.parentElement
      ?.querySelector<HTMLButtonElement>(`[data-tab="${next}"]`)
      ?.focus();
  }

  const visibleRooms = entries.filter(({ room }) => {
    const isActive = room.status === 'registration' || room.status === 'active';
    return tab === 'active' ? isActive : !isActive;
  });

  return (
    <ArtScreen hasUpperThread>
      <div className={styles.flow}>
        <header className={styles.navigation}>
          <Link className={styles.back} to="/" reloadDocument={documentNavigation}>
            <img src={back} alt="" />
            <span>На главную</span>
          </Link>
          <button type="button" className={styles.add} onClick={openSheet} aria-haspopup="dialog">
            <span aria-hidden="true">+</span>
            <span>Добавить</span>
          </button>
        </header>
        <div className={styles.heading}>
          <h1>МОИ КОМНАТЫ</h1>
          <p>Выбери комнату, чтобы продолжить игру</p>
        </div>
        <div className={styles.art} aria-hidden="true">
          <img className={styles.gifts} src={gifts} alt="" />
          <img className={styles.star} src={star} alt="" />
          <img className={styles.goldStar} src={goldStar} alt="" />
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
                onClick={() => chooseTab(value)}
                onKeyDown={moveBetweenTabs}
              >
                <span>{label}</span>
              </button>
            ))}
          </div>
          <div
            className={styles.panel}
            id={`${id}-list`}
            role="tabpanel"
            aria-labelledby={`${id}-${tab}`}
          >
            {visibleRooms.length > 0 ? (
              <ul className={styles.list}>
                {visibleRooms.map((entry) => (
                  <RoomRow
                    key={entry.room.id}
                    entry={entry}
                    onOpenRoom={onOpenRoom}
                    onRoomVisible={onRoomVisible}
                  />
                ))}
              </ul>
            ) : (
              !listStatus && (
                <p className={styles.note}>
                  {tab === 'active' ? 'Активных комнат пока нет.' : 'История пока пуста.'}
                </p>
              )
            )}
            {listStatus}
            {onLoadMore && <div ref={listEnd} aria-hidden="true" />}
            {tab === 'history' && (
              <p className={styles.note}>Здесь сохраняются завершённые игры.</p>
            )}
          </div>
        </section>
      </div>
      <BottomSheet title="Новая комната" titleRef={dialogTitle} dialogRef={dialog}>
        <p className={styles.sheetDescription}>Создай свою игру или вступи по приглашению.</p>
        <ActionLink
          className={styles.createAction}
          to="/rooms/new"
          reloadDocument={documentNavigation}
        >
          Создать комнату
        </ActionLink>
        <ActionLink variant="homeSecondary" to="/rooms/join" reloadDocument={documentNavigation}>
          ПРИСОЕДИНИТЬСЯ
        </ActionLink>
        <ActionButton variant="text" onClick={() => dialog.current?.close()}>
          Отмена
        </ActionButton>
      </BottomSheet>
    </ArtScreen>
  );
}
