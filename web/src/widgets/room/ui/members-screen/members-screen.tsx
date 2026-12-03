import { useRef, useState } from 'react';

import type { Membership } from '../../../../entities/room';
import { RoomLayout, formatParticipantCount } from '../../../../entities/room';
import bird from '../../../../shared/assets/create-room/invite-bird.png';
import star from '../../../../shared/assets/room/bird-star.svg';
import more from '../../../../shared/assets/room/member-actions.svg';
import goldStar from '../../../../shared/assets/room/members-gold.svg';
import people from '../../../../shared/assets/room/people-24.svg';
import { DisplayTitle, dialogTrigger } from '../../../../shared/ui';
import { TelegramProfileLink } from '../../../../shared/ui/telegram-profile-link';
import { MemberActions } from '../member-actions/member-actions';
import roomStyles from '../room-surface.module.css';
import styles from './members-screen.module.css';
import type { MembersScreenProps } from './model/types';

export function MembersScreen({
  room,
  members,
  telegramUsernames,
  onBack,
  onRemove,
  onRoleChange,
}: MembersScreenProps) {
  const [selectedId, setSelectedId] = useState<Membership['id']>();
  const list = useRef<HTMLUListElement>(null);
  const { manage_members: manageMembers, manage_admins: manageAdmins } = room.capabilities;
  const canRemove = (member: Membership) => manageMembers && member.role !== 'admin';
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
      <section
        className={`${roomStyles.paper} ${styles.card}`}
        aria-labelledby="room-members-count"
      >
        <h2 id="room-members-count">{formatParticipantCount(members.length)}</h2>
        {room.stats.participants > 0 && (
          <p>
            {room.stats.wishlists_filled} из {room.stats.participants} заполнили пожелания
          </p>
        )}
        {members.length ? (
          <ul className={styles.list} aria-label="Список участников" tabIndex={0} ref={list}>
            {members.map((member) => {
              const self = member.id === room.my_membership.id;
              const telegramUsername =
                telegramUsernames?.[member.user_id] ?? member.telegram_username;
              const role = member.role === 'admin' ? (self ? 'Организатор' : 'Администратор') : '';
              const participation = !member.participates
                ? 'Не участвует в обмене'
                : member.wishlist_filled
                  ? 'Пожелания заполнены'
                  : 'Пожелания не заполнены';
              return (
                <li className={styles.row} key={member.id}>
                  <img src={people} alt="" />
                  <div className={styles.rowText}>
                    <strong>
                      {member.display_name}
                      {self && ' · ты'}
                    </strong>
                    {telegramUsername && (
                      <TelegramProfileLink username={telegramUsername} className={styles.profile} />
                    )}
                    <span>{role ? `${role} · ${participation.toLowerCase()}` : participation}</span>
                  </div>
                  {!self && (manageAdmins || canRemove(member)) && (
                    <button
                      type="button"
                      className={styles.more}
                      aria-label={`Действия: ${member.display_name}`}
                      aria-haspopup="dialog"
                      onClick={dialogTrigger(() => setSelectedId(member.id))}
                    >
                      <img src={more} alt="" />
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        ) : (
          <p>В комнате пока нет участников.</p>
        )}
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
