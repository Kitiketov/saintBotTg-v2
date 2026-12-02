import type { FormEvent } from 'react';

import type { components } from '../../shared/api';
import gifts from '../../shared/assets/home/winter-gifts.png';
import goldStar from '../../shared/assets/room/wishes-gold.svg';
import star from '../../shared/assets/room/wishes-star.svg';
import { ActionButton, DisplayTitle, TextArea } from '../../shared/ui';
import { RoomLayout } from './screen-layout';
import styles from './room.module.css';

type Wishlist = components['schemas']['Wishlist'];
type Item = components['schemas']['WishlistItem'];

export function WishlistScreen({ roomName, items, comment, onCommentChange, onSave, onAdd, onEdit, onBack }: {
  roomName: string;
  items: Wishlist['items'];
  comment: string;
  onCommentChange: (value: string) => void;
  onSave: (patch: components['schemas']['WishlistPatch']) => void;
  onAdd: () => void;
  onEdit: (item: Item) => void;
  onBack: () => void;
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({ comment: comment || null });
  }

  return (
    <RoomLayout backLabel={roomName} onBack={onBack} compact>
      <DisplayTitle lines={['МОИ', 'ПОЖЕЛАНИЯ']} caption="Твой Санта увидит эти пожелания" captionSize="small" />
      <div className={styles.wishesArt} aria-hidden="true">
        <img className={styles.gifts} src={gifts} alt="" />
        <img className={styles.wishesStar} src={star} alt="" />
        <img className={styles.wishesGold} src={goldStar} alt="" />
      </div>
      <form className={`${styles.paper} ${styles.wishlist}`} onSubmit={submit}>
        <div className={styles.comment}>
          <label htmlFor="wishlist-comment">Комментарий для Санты</label>
          <TextArea
            id="wishlist-comment"
            value={comment}
            onChange={(event) => onCommentChange(event.target.value)}
            placeholder="Напиши пожелание…"
          />
        </div>
        <section className={styles.items}>
          <h2>Желаемые подарки</h2>
          <p>Добавь конкретные подарки, если уже есть идеи.</p>
          {items.map((item) => (
            <article key={item.id} className={styles.item}>
              <h3>{item.title}</h3>
              {item.comment && <p>{item.comment}</p>}
              {item.media.length > 0 && (
                <ul className={styles.itemPhotos}>
                  {item.media.map((photo, index) => (
                    <li key={photo.id}><img src={photo.url} alt={`Фото подарка ${index + 1}`} /></li>
                  ))}
                </ul>
              )}
              {item.url && /^https?:\/\//i.test(item.url) && (
                <a className={styles.itemLink} href={item.url} target="_blank" rel="noopener noreferrer">Открыть ссылку</a>
              )}
              <button type="button" onClick={() => onEdit(item)} aria-haspopup="dialog" aria-label={`Редактировать «${item.title}»`}>Редактировать</button>
            </article>
          ))}
          <ActionButton variant="addGift" className={styles.addGift} onClick={onAdd} aria-haspopup="dialog">Добавить подарок</ActionButton>
        </section>
        <ActionButton type="submit">Сохранить</ActionButton>
      </form>
    </RoomLayout>
  );
}
