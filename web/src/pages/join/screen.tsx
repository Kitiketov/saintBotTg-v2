import type { FormEvent, ReactNode } from 'react';

import type { components } from '../../shared/api';
import calendar from '../../shared/assets/controls/date.svg';
import coins from '../../shared/assets/controls/coins.svg';
import ticket from '../../shared/assets/join/ticket.png';
import envelope from '../../shared/assets/join/envelope.png';
import { ActionButton, ArtScreen, DisplayTitle, Field, StepNavigation, TextArea } from '../../shared/ui';
import styles from './join.module.css';
import { WishesArtwork } from './wishes-art';

type StepProps = {
  onBack: () => void;
  pending?: boolean;
  error?: string;
};

type JoinCodeProps = StepProps & {
  code: string;
  onCodeChange: (code: string) => void;
  onSubmit: (code: string) => void;
};

type JoinConfirmationProps = StepProps & {
  invitation: components['schemas']['InvitationPreview'];
  displayName: components['schemas']['User']['display_name'];
  onSubmit: () => void;
};

const numberFormat = new Intl.NumberFormat('ru-RU', { useGrouping: true });

function formatBudget(settings: components['schemas']['RoomSettings']) {
  const { budget_min: min, budget_max: max, currency } = settings;
  if (min == null && max == null) return null;
  const amount = min == null
    ? `до ${numberFormat.format(Number(max))}`
    : max == null
      ? `от ${numberFormat.format(Number(min))}`
      : `${numberFormat.format(Number(min))}–${numberFormat.format(Number(max))}`;
  if (!currency) return amount;
  const currencyFormat = new Intl.NumberFormat('ru-RU', { style: 'currency', currency });
  const symbol = currencyFormat.formatToParts(0).find((part) => part.type === 'currency');
  return `${amount} ${symbol?.value ?? currency}`;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
  }).format(new Date(value)).replace(/\sг\.$/, '');
}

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

export function JoinCodeScreen({ code, onCodeChange, onSubmit, onBack, pending, error }: JoinCodeProps) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (code.trim() && !pending) onSubmit(code.trim());
  }

  return (
    <StepScreen step={1} onBack={onBack}>
      <DisplayTitle lines={['ВСТУПИТЬ В', 'КОМНАТУ']} caption="Введи код приглашения" />
      <div className={styles.ticket} aria-hidden="true"><img src={ticket} alt="" /></div>
      <form className={styles.card} onSubmit={submit} aria-busy={pending}>
        <div className={styles.fieldGroup}>
          <label className={styles.codeLabel} htmlFor="invitation-code">Код комнаты</label>
          <Field
            id="invitation-code"
            value={code}
            onChange={(event) => onCodeChange(event.target.value)}
            aria-describedby="code-hint"
            autoCapitalize="off"
            autoCorrect="off"
            autoComplete="off"
            spellCheck={false}
            required
          />
          <p className={styles.hint} id="code-hint">Код можно получить у организатора</p>
        </div>
        {error && <p className={styles.error} role="alert">{error}</p>}
        <ActionButton type="submit" disabled={!code.trim() || pending}>
          {pending ? 'Проверяем…' : 'Далее  →'}
        </ActionButton>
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
                <div><dt>Дата обмена</dt><dd>{formatDate(eventDate)}</dd></div>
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
        <ActionButton type="submit" disabled={!invitation.can_join || pending}>
          {pending ? 'Вступаем…' : 'Далее  →'}
        </ActionButton>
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
  return (
    <StepScreen step={3} onBack={onBack}>
      <DisplayTitle lines={['МОИ', 'ПОЖЕЛАНИЯ']} caption={roomName + ' · можно заполнить позже'} captionSize="small" />
      <WishesArtwork />
      <form
        className={styles.wishesCard}
        aria-busy={pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (!pending) onSave({ comment: comment || null });
        }}
      >
        <h2>Расскажи о себе</h2>
        <div className={styles.comment}>
          <label htmlFor="join-comment">Комментарий для Санты</label>
          <TextArea
            id="join-comment"
            value={comment}
            onChange={(event) => onCommentChange(event.target.value)}
            placeholder="Увлечения, любимые вещи, что лучше не дарить…"
          />
        </div>
        <div className={styles.giftList}>
          <h3>Желаемые подарки</h3>
          <p>Добавь конкретные подарки, если уже есть идеи.</p>
          <ActionButton variant="addGift" className={styles.secondaryWishesAction} onClick={onAddGift} disabled={pending}>Добавить подарок</ActionButton>
        </div>
        {error && <p className={styles.error} role="alert">{error}</p>}
        <ActionButton type="submit" disabled={pending}>{pending ? 'Сохраняем…' : 'Сохранить и войти'}</ActionButton>
        <ActionButton variant="text" className={styles.secondaryWishesAction} onClick={onSkip} disabled={pending}>Пропустить и войти</ActionButton>
      </form>
    </StepScreen>
  );
}
