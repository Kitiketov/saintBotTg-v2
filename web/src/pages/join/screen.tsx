import type { FormEvent, ReactNode } from 'react';

import type { components } from '../../shared/api';
import { formatBudget, formatExchangeDate } from '../../shared/lib/room-format';
import calendar from '../../shared/assets/controls/date.svg';
import coins from '../../shared/assets/controls/coins.svg';
import ticket from '../../shared/assets/join/ticket.png';
import envelope from '../../shared/assets/join/envelope.png';
import { ActionButton, ArtScreen, CodeInput, DisplayTitle, Field, NextButton, StepNavigation, TextArea } from '../../shared/ui';
import { MAX_WISHLIST_COMMENT, wishlistCommentTooLong } from '../../features/wishlist';
import styles from './join.module.css';
import { WishesArtwork } from './wishes-art';

type StepProps = {
  onBack: () => void;
  pending?: boolean;
  error?: string;
};

type JoinCodeProps = StepProps & {
  code: string;
  codeLength: number;
  onCodeChange: (code: string) => void;
  onSubmit: (code: string) => void;
};

type JoinConfirmationProps = StepProps & {
  invitation: components['schemas']['InvitationPreview'];
  displayName: components['schemas']['User']['display_name'];
  onSubmit: () => void;
};

function StepScreen({ step, onBack, children }: { step: 1 | 2 | 3; onBack: () => void; children: ReactNode }) {
  return (
    <ArtScreen hasUpperThread>
      <div className={styles.flow}>
        <StepNavigation step={step} onBack={onBack} />
        {children}
      </div>
    </ArtScreen>
  );
}

export function JoinCodeScreen({ code, codeLength, onCodeChange, onSubmit, onBack, pending, error }: JoinCodeProps) {
  const canSubmit = code.length === codeLength;

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (canSubmit && !pending) onSubmit(code);
  }

  return (
    <StepScreen step={1} onBack={onBack}>
      <DisplayTitle lines={['ВСТУПИТЬ В', 'КОМНАТУ']} caption="Введи код приглашения" />
      <div className={styles.ticket} aria-hidden="true"><img src={ticket} alt="" /></div>
      <form className={styles.card} onSubmit={submit} aria-busy={pending}>
        <div className={styles.fieldGroup}>
          <label className={styles.codeLabel} htmlFor="invitation-code">Код комнаты</label>
          <CodeInput
            id="invitation-code"
            length={codeLength}
            value={code}
            onValueChange={onCodeChange}
            aria-describedby="code-hint"
            aria-invalid={Boolean(error)}
            disabled={pending}
            required
          />
          <p className={styles.hint} id="code-hint">В коде {codeLength} символов. Его можно получить у организатора.</p>
        </div>
        {error && <p className={styles.error} role="alert">{error}</p>}
        <NextButton disabled={!canSubmit} pendingLabel={pending ? 'Проверяем…' : undefined} />
      </form>
    </StepScreen>
  );
}

export function JoinConfirmationScreen({ invitation, displayName, onSubmit, onBack, pending, error }: JoinConfirmationProps) {
  const budget = formatBudget(invitation.settings);
  const eventDate = invitation.settings.exchange_date;

  return (
    <StepScreen step={2} onBack={onBack}>
      <DisplayTitle lines={['ПОДТВЕРДИ', 'ВСТУПЛЕНИЕ']} caption="Проверь, всё ли верно" />
      <div className={styles.envelope} aria-hidden="true"><img src={envelope} alt="" /></div>
      <form
        className={`${styles.card} ${styles.confirmation}`}
        aria-busy={pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (invitation.can_join && !pending) onSubmit();
        }}
      >
        <div className={styles.roomHeader}>
          <h2>{invitation.name}</h2>
          <p className={styles.hint}>Проверь данные перед вступлением</p>
        </div>
        {(budget || eventDate) && (
          <dl className={styles.details}>
            {budget && (
              <div>
                <img src={coins} alt="" />
                <div><dt>Стоимость подарка</dt><dd>{budget}</dd></div>
              </div>
            )}
            {eventDate && (
              <div>
                <img src={calendar} alt="" />
                <div><dt>Дата обмена</dt><dd>{formatExchangeDate(eventDate)}</dd></div>
              </div>
            )}
          </dl>
        )}
        <div className={styles.fieldGroup}>
          <label htmlFor="participant-name">Твоё имя</label>
          <Field id="participant-name" value={displayName} readOnly aria-describedby="name-hint" />
          <p className={styles.hint} id="name-hint">Так тебя увидят другие участники</p>
        </div>
        {!invitation.can_join && <p className={styles.error} role="status">Вступление недоступно</p>}
        {error && <p className={styles.error} role="alert">{error}</p>}
        <NextButton disabled={!invitation.can_join} pendingLabel={pending ? 'Вступаем…' : undefined} />
      </form>
    </StepScreen>
  );
}

type JoinWishesProps = StepProps & {
  roomName: string;
  comment: string;
  onCommentChange: (comment: string) => void;
  onSave: (wishlist: components['schemas']['WishlistPatch']) => void;
  onAddGift: () => void;
  onSkip: () => void;
};

export function JoinWishesScreen({
  roomName, comment, onCommentChange, onSave, onAddGift, onSkip, onBack, pending, error,
}: JoinWishesProps) {
  const tooLong = wishlistCommentTooLong(comment);
  return (
    <StepScreen step={3} onBack={onBack}>
      <DisplayTitle lines={['МОИ', 'ПОЖЕЛАНИЯ']} caption={roomName + ' · можно заполнить позже'} captionSize="small" />
      <WishesArtwork />
      <form
        className={styles.wishesCard}
        aria-busy={pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (!pending && !tooLong) onSave({ comment: comment || null });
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
          <ActionButton variant="addGift" className={styles.secondaryWishesAction} onClick={onAddGift} disabled={pending || tooLong}>Добавить подарок</ActionButton>
        </div>
        {error && <p className={styles.error} role="alert">{error}</p>}
        <ActionButton type="submit" disabled={pending || tooLong}>{pending ? 'Сохраняем…' : 'Сохранить и войти'}</ActionButton>
        <ActionButton variant="text" className={styles.secondaryWishesAction} onClick={onSkip} disabled={pending}>Пропустить и войти</ActionButton>
      </form>
    </StepScreen>
  );
}
