import { MAX_WISHLIST_COMMENT, wishlistCommentTooLong } from '../../../../features/wishlist';
import { ActionButton, DisplayTitle, TextArea } from '../../../../shared/ui';
import cardStyles from '../join-card.module.css';
import { StepScreen } from '../join-step/join-step';
import { WishesArtwork } from '../wishes-artwork/wishes-artwork';
import styles from './join-wishes-screen.module.css';
import type { JoinWishesProps } from './model/types';

export function JoinWishesScreen({
  roomName,
  comment,
  onCommentChange,
  onSave,
  onAddGift,
  onSkip,
  onBack,
  pending,
  error,
}: JoinWishesProps) {
  const tooLong = wishlistCommentTooLong(comment);
  return (
    <StepScreen step={3} onBack={onBack}>
      <DisplayTitle
        lines={['МОИ', 'ПОЖЕЛАНИЯ']}
        caption={roomName + ' · можно заполнить позже'}
        captionSize="small"
      />
      <WishesArtwork />
      <form
        className={styles.wishesCard}
        aria-busy={pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (!pending && !tooLong) {
            onSave({ comment: comment || null });
          }
        }}
      >
        <h2>Расскажи о себе</h2>
        <div className={styles.comment}>
          <label htmlFor="join-comment">Комментарий для Санты</label>
          <TextArea
            id="join-comment"
            value={comment}
            disabled={pending}
            aria-describedby="join-comment-limit"
            aria-invalid={tooLong}
            onChange={(event) => onCommentChange(event.target.value)}
            placeholder="Увлечения, любимые вещи, что лучше не дарить…"
          />
          <small id="join-comment-limit">До {MAX_WISHLIST_COMMENT} символов.</small>
        </div>
        <div className={styles.giftList}>
          <h3>Желаемые подарки</h3>
          <p>Добавь конкретные подарки, если уже есть идеи.</p>
          <ActionButton
            variant="addGift"
            className={styles.secondaryWishesAction}
            onClick={onAddGift}
            disabled={pending || tooLong}
          >
            Добавить подарок
          </ActionButton>
        </div>
        {error && (
          <p className={cardStyles.error} role="alert">
            {error}
          </p>
        )}
        <ActionButton type="submit" disabled={pending || tooLong}>
          {pending ? 'Сохраняем…' : 'Сохранить и войти'}
        </ActionButton>
        <ActionButton
          variant="text"
          className={styles.secondaryWishesAction}
          onClick={onSkip}
          disabled={pending}
        >
          Пропустить и войти
        </ActionButton>
      </form>
    </StepScreen>
  );
}
