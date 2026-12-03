import type { JoinConfirmationProps } from './model/types';

import { formatBudget,formatExchangeDate } from '../../../../entities/room';

import calendar from '../../../../shared/assets/controls/date.svg';

import coins from '../../../../shared/assets/controls/coins.svg';


import envelope from '../../../../shared/assets/join/envelope.png';

import { DisplayTitle,Field,NextButton } from '../../../../shared/ui';


import stylesPart1 from '../join-card.module.css';
import styles from './join-confirmation-screen.module.css';



import { StepScreen } from '../join-step/join-step';





export function JoinConfirmationScreen({ invitation, displayName, onSubmit, onBack, pending, error }: JoinConfirmationProps) {
  const budget = formatBudget(invitation.settings);
  const eventDate = invitation.settings.exchange_date;

  return (
    <StepScreen step={2} onBack={onBack}>
      <DisplayTitle lines={['ПОДТВЕРДИ', 'ВСТУПЛЕНИЕ']} caption="Проверь, всё ли верно" />
      <div className={styles.envelope} aria-hidden="true"><img src={envelope} alt="" /></div>
      <form
        className={`${stylesPart1.card} ${stylesPart1.confirmation}`}
        aria-busy={pending}
        onSubmit={(event) => {
          event.preventDefault();
          if (invitation.can_join && !pending) onSubmit();
        }}
      >
        <div className={styles.roomHeader}>
          <h2>{invitation.name}</h2>
          <p className={stylesPart1.hint}>Проверь данные перед вступлением</p>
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
        <div className={stylesPart1.fieldGroup}>
          <label htmlFor="participant-name">Твоё имя</label>
          <Field id="participant-name" value={displayName} readOnly aria-describedby="name-hint" />
          <p className={stylesPart1.hint} id="name-hint">Так тебя увидят другие участники</p>
        </div>
        {!invitation.can_join && <p className={stylesPart1.error} role="status">Вступление недоступно</p>}
        {error && <p className={stylesPart1.error} role="alert">{error}</p>}
        <NextButton disabled={!invitation.can_join} pendingLabel={pending ? 'Вступаем…' : undefined} />
      </form>
    </StepScreen>
  );
}
