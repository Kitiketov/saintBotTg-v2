import { RoomLayout, RoomRules } from '../../../../entities/room';
import { GiftCard } from '../../../../entities/wishlist';
import { TelegramProfileLink } from '../../../../shared/ui/telegram-profile-link';
import { RoomArt } from '../room-art/room-art';
import roomStyles from '../room-surface.module.css';
import type { RecipientScreenProps } from './model/types';
import styles from './recipient-screen.module.css';

export function RecipientScreen({ room, data, telegramUsername, onBack }: RecipientScreenProps) {
  const username = telegramUsername ?? data.recipient_telegram_username;
  return (
    <RoomLayout compact backLabel={room.name} onBack={onBack}>
      <header className={styles.recipientTitle}>
        <h1>
          <span>ТЫ ДАРИШЬ</span>
          <strong>{data.recipient.display_name}</strong>
        </h1>
        {username && (
          <TelegramProfileLink username={username} className={styles.recipientProfile} />
        )}
      </header>
      <RoomArt scene="recipient" />
      <section className={`${roomStyles.paper} ${styles.recipientCard} ${roomStyles.items}`}>
        <RoomRules settings={room.settings} brief />
        {data.wishlist.comment && (
          <div>
            <h2>Комментарий для Санты</h2>
            <p>{data.wishlist.comment}</p>
          </div>
        )}
        {data.wishlist.items.length > 0 ? (
          <>
            <h2>Желаемые подарки</h2>
            {data.wishlist.items.map((item) => (
              <GiftCard key={item.id} item={item} />
            ))}
          </>
        ) : (
          !data.wishlist.comment && <p>Получатель пока не оставил пожеланий.</p>
        )}
      </section>
    </RoomLayout>
  );
}
