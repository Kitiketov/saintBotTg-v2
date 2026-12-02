import { useId, useRef } from 'react';
import type { FormEvent, ReactNode } from 'react';

import type { components } from '../../shared/api';
import calendar from '../../shared/assets/controls/calendar.svg';
import coins from '../../shared/assets/create-room/coins-icon.svg';
import date from '../../shared/assets/create-room/date-icon.svg';
import gift from '../../shared/assets/create-room/gift-icon.svg';
import tree from '../../shared/assets/create-room/choice-tree.svg';
import giftBox from '../../shared/assets/create-room/choice-gift-box.svg';
import giftBow from '../../shared/assets/create-room/choice-gift-bow.svg';
import letter from '../../shared/assets/create-room/choice-letter.svg';
import checked from '../../shared/assets/create-room/choice-selected.svg';
import unchecked from '../../shared/assets/create-room/choice-unselected.svg';
import { exchangeTypeLabels } from '../../shared/lib/room-format';
import { ActionButton, NextButton } from '../../shared/ui';
import styles from './create-room.module.css';

type Settings = components['schemas']['RoomSettings'];
export type RulesDraft = {
  min: string;
  max: string;
  date: string;
  exchangeType: Settings['exchange_type'];
};

const options = [
  { value: 'together', title: exchangeTypeLabels.together, description: 'Соберитесь вместе и вручите подарки лично.' },
  { value: 'secret', title: exchangeTypeLabels.secret, description: 'Оставьте подарок так, чтобы получатель нашёл его сам.' },
] as const;

const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
});

function parseBudget(value: string) {
  const normalized = value.replace(/\s/g, '').replace(',', '.');
  if (!normalized) return null;
  return /^\d+(?:\.\d+)?$/.test(normalized) ? Number(normalized) : NaN;
}

export function RuleHeading({ icon, title, caption, id }: { icon: string; title: string; caption: string; id: string }) {
  return (
    <div className={styles.ruleHeading}>
      <img src={icon} alt="" />
      <div>
        <h2 id={id}>{title}</h2>
        <p>{caption}</p>
      </div>
    </div>
  );
}

export function ExchangeOptionArt({ value }: { value: Settings['exchange_type'] }) {
  return (
    <span className={styles.choiceArt} aria-hidden="true">
      {value === 'together' ? (
        <><img src={tree} alt="" /><img src={giftBox} alt="" /><img src={giftBow} alt="" /></>
      ) : <img className={styles.letter} src={letter} alt="" />}
    </span>
  );
}

export function RulesForm({ draft, onChange, onNext, error, onError, canFixError, pending, heading, submitLabel, currency = 'RUB' }: {
  draft: RulesDraft;
  onChange: (draft: RulesDraft) => void;
  onNext: (settings: Settings) => void;
  error: string;
  onError: (message: string) => void;
  canFixError?: boolean;
  pending: boolean;
  heading?: ReactNode;
  submitLabel?: string;
  currency?: Settings['currency'];
}) {
  const currencyFormat = new Intl.NumberFormat('ru-RU', { style: 'currency', currency });
  const symbol = currencyFormat.formatToParts(0).find((part) => part.type === 'currency')?.value ?? currency;
  const budgetHint = useId();
  const budgetStart = useRef<HTMLInputElement>(null);
  const min = parseBudget(draft.min);
  const max = parseBudget(draft.max);
  const invalidMin = min !== null && !Number.isFinite(min);
  const invalidMax = max !== null && !Number.isFinite(max);
  const inverted = min !== null && max !== null && min > max && !invalidMin && !invalidMax;
  const budgetError = invalidMin || invalidMax ? 'Укажи бюджет числом от нуля.'
    : inverted ? 'Минимальный бюджет должен быть не больше максимального.' : '';
  const update = (patch: Partial<RulesDraft>) => {
    onError('');
    onChange({ ...draft, ...patch });
  };

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || budgetError) return;
    onNext({ budget_min: min, budget_max: max, currency, exchange_date: draft.date || null, exchange_type: draft.exchangeType });
  }

  return (
    <form className={`${styles.card} ${styles.rulesCard}`} onSubmit={submit} aria-busy={pending}>
      {heading}
      <section className={styles.ruleGroup} aria-labelledby="create-budget">
        <RuleHeading id="create-budget" icon={coins} title="Стоимость подарка" caption="Укажи примерный бюджет" />
        <div className={styles.budgets}>
          <label><span aria-hidden="true">от</span><input ref={budgetStart} aria-label="Минимальный бюджет" aria-invalid={invalidMin || inverted} aria-describedby={invalidMin || inverted ? budgetHint : undefined} inputMode="decimal" value={draft.min} onChange={(event) => update({ min: event.target.value })} /><span aria-hidden="true">{symbol}</span></label>
          <label><span aria-hidden="true">до</span><input aria-label="Максимальный бюджет" aria-invalid={invalidMax || inverted} aria-describedby={invalidMax || inverted ? budgetHint : undefined} inputMode="decimal" value={draft.max} onChange={(event) => update({ max: event.target.value })} /><span aria-hidden="true">{symbol}</span></label>
        </div>
        {budgetError && <p className={styles.error} id={budgetHint} role="alert">{budgetError}</p>}
      </section>
      <section className={styles.ruleGroup} aria-labelledby="create-date">
        <RuleHeading id="create-date" icon={date} title="Дата обмена" caption="Когда планируется вручение подарков?" />
        <label className={styles.dateFace}>
          <span aria-hidden="true">{draft.date ? dateFormat.format(new Date(draft.date)).replace(/\sг\.$/, '') : 'Выбрать дату'}</span>
          <img alt="" src={calendar} />
          <input type="date" aria-labelledby="create-date" value={draft.date} onChange={(event) => update({ date: event.target.value })} />
        </label>
      </section>
      <section className={styles.ruleGroup} role="radiogroup" aria-labelledby="create-exchange">
        <RuleHeading id="create-exchange" icon={gift} title="Способ вручения" caption="Как будете вручать подарки?" />
        {options.map(({ value, title, description }) => {
          const selected = draft.exchangeType === value;
          return (
            <label key={value} className={styles.choice} data-selected={selected}>
              <input type="radio" name="exchange-type" value={value} checked={selected} onChange={() => update({ exchangeType: value })} aria-label={title} />
              <ExchangeOptionArt value={value} />
              <span><strong>{title}</strong><small>{description}</small></span>
              <img src={selected ? checked : unchecked} alt="" />
            </label>
          );
        })}
      </section>
      {error && <p className={styles.error} role="alert">{error}</p>}
      {error && canFixError && (
        <ActionButton variant="text" onClick={() => {
          onError('');
          budgetStart.current?.focus();
        }}>Исправить данные</ActionButton>
      )}
      {submitLabel ? <ActionButton type="submit" disabled={pending || Boolean(budgetError)}>{submitLabel}</ActionButton>
        : <NextButton disabled={Boolean(budgetError)} pendingLabel={pending ? 'Создаём…' : undefined} />}
    </form>
  );
}
