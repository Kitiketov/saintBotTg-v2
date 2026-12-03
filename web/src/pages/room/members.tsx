import { useRef, useState } from 'react';

import type { components } from '../../shared/api';
import bird from '../../shared/assets/create-room/invite-bird.png';
import more from '../../shared/assets/room/member-actions.svg';
import goldStar from '../../shared/assets/room/members-gold.svg';
import people from '../../shared/assets/room/people-24.svg';
import star from '../../shared/assets/room/bird-star.svg';
import { formatParticipantCount } from '../../shared/lib/room-format';
import { DisplayTitle, dialogTrigger } from '../../shared/ui';
import { MemberActions } from './member-actions';
import { RoomLayout } from './screen-layout';
import { TelegramProfileLink } from './telegram-profile-link';
import styles from './members.module.css';
import roomStyles from './room.module.css';

type Room = components['schemas']['RoomDetail'];
type Member = components['schemas']['Membership'];

export function MembersScreen({ room, members, telegramUsernames, onBack, onRemove, onRoleChange }: {
  room: Pick<Room, 'name' | 'my_membership' | 'stats' | 'capabilities'>;
  members: Member[];
  telegramUsernames?: Readonly<Record<string, string>>;
  onBack: () => void;
  onRemove: (memberId: Member['id']) => void;
  onRoleChange: (memberId: Member['id'], role: Member['role']) => void;
}) {
  const [selectedId, setSelectedId] = useState<Member['id']>();
  const list = useRef<HTMLUListElement>(null);
  const { manage_members: manageMembers, manage_admins: manageAdmins } = room.capabilities;
  const canRemove = (member: Member) => manageMembers && member.role !== 'admin';
  const selected = members.find((member) => member.id === selectedId);

  return (
    <RoomLayout backLabel={room.name} onBack={onBack}>
      <DisplayTitle
        className={styles.title}
        lines={['УЧАСТНИКИ']}
        caption={manageMembers || manageAdmins ? 'Управление составом комнаты' : 'Состав комнаты'}
      />
      <div className={styles.art} aria-hidden="true">
        <img className={styles.bird} src={bird} alt="" />
        <img className={styles.star} src={star} alt="" />
        <img className={styles.gold} src={goldStar} alt="" />
      </div>
      <section className={`${roomStyles.paper} ${styles.card}`} aria-labelledby="room-members-count">
        <h2 id="room-members-count">{formatParticipantCount(members.length)}</h2>
        {room.stats.participants > 0 && (
          <p>{room.stats.wishlists_filled} из {room.stats.participants} заполнили пожелания</p>
        )}
        {members.length ? (
          <ul className={styles.list} aria-label="Список участников" tabIndex={0} ref={list}>
            {members.map((member) => {
              const self = member.id === room.my_membership.id;
              const telegramUsername = telegramUsernames?.[member.user_id] ?? member.telegram_username;
              const role = member.role === 'admin' ? (self ? 'Организатор' : 'Администратор') : '';
              const participation = !member.participates ? 'Не участвует в обмене'
                : member.wishlist_filled ? 'Пожелания заполнены' : 'Пожелания не заполнены';
              return (
                <li className={styles.row} key={member.id}>
                  <img src={people} alt="" />
                  <div className={styles.rowText}>
                    <strong>{member.display_name}{self && ' · ты'}</strong>
                    {telegramUsername && <TelegramProfileLink username={telegramUsername} className={styles.profile} />}
                    <span>{role ? `${role} · ${participation.toLowerCase()}` : participation}</span>
                  </div>
                  {!self && (manageAdmins || canRemove(member)) && (
                    <button
                      type="button"
                      className={styles.more}
                      aria-label={`Действия: ${member.display_name}`}
                      aria-haspopup="dialog"
                      onClick={dialogTrigger(() => setSelectedId(member.id))}
                    ><img src={more} alt="" /></button>
                  )}
                </li>
              );
            })}
          </ul>
        ) : <p>В комнате пока нет участников.</p>}
      </section>
      {selected && (
        <MemberActions
          member={selected}
          canRemove={canRemove(selected)}
          canChangeRole={manageAdmins}
          onClose={() => setSelectedId(undefined)}
          onRemove={() => {
            list.current?.focus({ preventScroll: true });
            setSelectedId(undefined);
            onRemove(selected.id);
          }}
          onRoleChange={(role) => onRoleChange(selected.id, role)}
        />
      )}
    </RoomLayout>
  );
}
