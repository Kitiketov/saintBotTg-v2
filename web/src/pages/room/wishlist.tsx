import type { FormEvent } from 'react';

import type { components } from '../../shared/api';
import gifts from '../../shared/assets/home/winter-gifts.png';
import goldStar from '../../shared/assets/room/wishes-gold.svg';
import star from '../../shared/assets/room/wishes-star.svg';
import { ActionButton, DisplayTitle, TextArea, MotionStar } from '../../shared/ui';
import { GiftCard } from './gift-card';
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
        <MotionStar className={styles.wishesStar} src={star} />
        <MotionStar className={styles.wishesGold} src={goldStar} tone="gold" />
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
          {items.map((item) => <GiftCard key={item.id} item={item} onEdit={onEdit} />)}
          <ActionButton variant="addGift" className={styles.addGift} onClick={onAdd} aria-haspopup="dialog">Добавить подарок</ActionButton>
        </section>
        <ActionButton type="submit">Сохранить</ActionButton>
      </form>
    </RoomLayout>
  );
}
