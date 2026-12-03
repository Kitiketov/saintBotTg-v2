import { useEffect, useRef } from 'react';

import arrow from '../../../../shared/assets/rooms/row-arrow.svg';
import { formatParticipantCount } from '../../lib/format';
import { statuses } from '../../model/room-status-labels';
import type { RoomRowProps } from './model/types';
import styles from './room-row.module.css';

export function RoomRow({ entry, onOpenRoom, onRoomVisible }: RoomRowProps) {
  const { room, participantCount, invitationCode } = entry;
  const row = useRef<HTMLLIElement>(null);
  const needsInvitation = room.status === 'registration' && room.my_membership.role === 'admin';
  useEffect(() => {
    if (!row.current || !onRoomVisible || !needsInvitation) {
      return;
    }
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting) {
          onRoomVisible(room.id);
          observer.disconnect();
        }
      },
      { rootMargin: '120px' },
    );
    observer.observe(row.current);
    return () => observer.disconnect();
  }, [needsInvitation, onRoomVisible, room.id]);
  const role = room.my_membership.role === 'admin' ? 'Организатор' : 'Участник';
  const meta =
    participantCount === undefined ? role : `${role} · ${formatParticipantCount(participantCount)}`;

  return (
    <li ref={row}>
      <button className={styles.row} type="button" onClick={() => onOpenRoom(room)}>
        <span className={styles.rowText}>
          <strong>{room.name}</strong>
          <span className={styles.rowStatus}>
            {statuses[room.status]}
            {invitationCode && (
              <small className={styles.invitationCode}>
                <span className={styles.codeLabel}>Код </span>
                {invitationCode}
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
