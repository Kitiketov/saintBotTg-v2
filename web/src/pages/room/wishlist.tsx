import type { FormEvent } from 'react';

import { MAX_WISHLIST_COMMENT, wishlistCommentTooLong } from '../../features/wishlist';
import type { components } from '../../shared/api';
import gifts from '../../shared/assets/home/winter-gifts.png';
import goldStar from '../../shared/assets/room/wishes-gold.svg';
import star from '../../shared/assets/room/wishes-star.svg';
import { ActionButton, DisplayTitle, TextArea, dialogTrigger } from '../../shared/ui';
import { GiftCard } from './gift-card';
import { RoomLayout } from './screen-layout';
import styles from './room.module.css';

type Wishlist = components['schemas']['Wishlist'];
type Item = components['schemas']['WishlistItem'];

export function WishlistScreen({ roomName, items, comment, onCommentChange, onSave, onAdd, onEdit, onBack, pending = false }: {
  roomName: string;
  items: Wishlist['items'];
  comment: string;
  onCommentChange: (value: string) => void;
  onSave: (patch: components['schemas']['WishlistPatch']) => void;
  onAdd: () => void;
  onEdit: (item: Item) => void;
  onBack: () => void;
  pending?: boolean;
}) {
  const tooLong = wishlistCommentTooLong(comment);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!pending && !tooLong) onSave({ comment: comment || null });
  }

  return (
    <RoomLayout backLabel={roomName} onBack={onBack} compact>
      <DisplayTitle lines={['МОИ', 'ПОЖЕЛАНИЯ']} caption="Твой Санта увидит эти пожелания" captionSize="small" />
      <div className={styles.wishesArt} aria-hidden="true">
        <img className={styles.gifts} src={gifts} alt="" />
        <img className={styles.wishesStar} src={star} alt="" />
        <img className={styles.wishesGold} src={goldStar} alt="" />
      </div>
      <form className={`${styles.paper} ${styles.wishlist}`} onSubmit={submit} aria-busy={pending}>
        <div className={styles.comment}>
          <label htmlFor="wishlist-comment">Комментарий для Санты</label>
          <TextArea
            id="wishlist-comment"
            value={comment}
            disabled={pending}
            aria-describedby="wishlist-comment-limit"
            aria-invalid={tooLong}
            onChange={(event) => onCommentChange(event.target.value)}
            placeholder="Напиши пожелание…"
          />
          <small id="wishlist-comment-limit">До {MAX_WISHLIST_COMMENT} символов.</small>
        </div>
        <section className={styles.items}>
          <h2>Желаемые подарки</h2>
          <p>Добавь конкретные подарки, если уже есть идеи.</p>
          {items.map((item) => <GiftCard key={item.id} item={item} onEdit={pending ? undefined : onEdit} />)}
          <ActionButton variant="addGift" className={styles.addGift} onClick={dialogTrigger(onAdd)} disabled={pending} aria-haspopup="dialog">Добавить подарок</ActionButton>
        </section>
        <ActionButton type="submit" disabled={pending || tooLong}>{pending ? 'Подожди…' : 'Сохранить'}</ActionButton>
      </form>
    </RoomLayout>
  );
}
