import { formatBudget, formatExchangeDate } from '../../../../entities/room';
import coins from '../../../../shared/assets/controls/coins.svg';
import calendar from '../../../../shared/assets/controls/date.svg';
import envelope from '../../../../shared/assets/join/envelope.png';
import { DisplayTitle, Field, NextButton } from '../../../../shared/ui';
import cardStyles from '../join-card.module.css';
import { StepScreen } from '../join-step/join-step';
import styles from './join-confirmation-screen.module.css';
import type { JoinConfirmationProps } from './model/types';

export function JoinConfirmationScreen({
  invitation,
  displayName,
  onSubmit,
  onBack,
  pending,
  error,
}: JoinConfirmationProps) {
  const budget = formatBudget(invitation.settings);
  const eventDate = invitation.settings.exchange_date;

  return (
    <StepScreen step={2} onBack={onBack}>
      <DisplayTitle lines={['ПОДТВЕРДИ', 'ВСТУПЛЕНИЕ']} caption="Проверь, всё ли верно" />
      <div className={styles.envelope} aria-hidden="true">
        <img src={envelope} alt="" />
      </div>
      <form
        className={`${cardStyles.card} ${cardStyles.confirmation}`}
        aria-busy={pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (invitation.can_join && !pending) {
            onSubmit();
          }
        }}
      >
        <div className={styles.roomHeader}>
          <h2>{invitation.name}</h2>
          <p className={cardStyles.hint}>Проверь данные перед вступлением</p>
        </div>
        {(budget || eventDate) && (
          <dl className={styles.details}>
            {budget && (
              <div>
                <img src={coins} alt="" />
                <div>
                  <dt>Стоимость подарка</dt>
                  <dd>{budget}</dd>
                </div>
              </div>
            )}
            {eventDate && (
              <div>
                <img src={calendar} alt="" />
                <div>
                  <dt>Дата обмена</dt>
                  <dd>{formatExchangeDate(eventDate)}</dd>
                </div>
              </div>
            )}
          </dl>
        )}
        <div className={cardStyles.fieldGroup}>
          <label htmlFor="participant-name">Твоё имя</label>
          <Field id="participant-name" value={displayName} readOnly aria-describedby="name-hint" />
          <p className={cardStyles.hint} id="name-hint">
            Так тебя увидят другие участники
          </p>
        </div>
        {!invitation.can_join && (
          <p className={cardStyles.error} role="status">
            Вступление недоступно
          </p>
        )}
        {error && (
          <p className={cardStyles.error} role="alert">
            {error}
          </p>
        )}
        <NextButton
          disabled={!invitation.can_join}
          pendingLabel={pending ? 'Вступаем…' : undefined}
        />
      </form>
    </StepScreen>
  );
}
