import type { FormEvent } from 'react';
import { useId, useRef } from 'react';

import { exchangeTypeLabels } from '../../../../entities/room';
import calendar from '../../../../shared/assets/controls/calendar.svg';
import checked from '../../../../shared/assets/create-room/choice-selected.svg';
import unchecked from '../../../../shared/assets/create-room/choice-unselected.svg';
import coins from '../../../../shared/assets/create-room/coins-icon.svg';
import date from '../../../../shared/assets/create-room/date-icon.svg';
import gift from '../../../../shared/assets/create-room/gift-icon.svg';
import { ActionButton, NextButton } from '../../../../shared/ui';
import type { RulesDraft } from '../../model/types';
import { validateBudget } from '../../model/validate-budget';
import { ExchangeOptionArt } from '../exchange-option-art/exchange-option-art';
import { RuleHeading } from '../rule-heading/rule-heading';
import cardStyles from '../setup-card.module.css';
import type { RulesFormProps } from './model/types';
import styles from './rules-form.module.css';

const options = [
  {
    value: 'together',
    title: exchangeTypeLabels.together,
    description: 'Соберитесь вместе и вручите подарки лично.',
  },
  {
    value: 'secret',
    title: exchangeTypeLabels.secret,
    description: 'Оставьте подарок так, чтобы получатель нашёл его сам.',
  },
] as const;

const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});

export function RulesForm({
  draft,
  onChange,
  onNext,
  error,
  onError,
  canFixError,
  pending,
  heading,
  submitLabel,
  currency = 'RUB',
}: RulesFormProps) {
  const currencyFormat = new Intl.NumberFormat('ru-RU', { style: 'currency', currency });
  const symbol =
    currencyFormat.formatToParts(0).find((part) => part.type === 'currency')?.value ?? currency;
  const budgetHint = useId();
  const budgetStart = useRef<HTMLInputElement>(null);
  const { min, max, invalidMin, invalidMax, inverted, budgetError } = validateBudget(draft);
  const update = (patch: Partial<RulesDraft>) => {
    onError('');
    onChange({ ...draft, ...patch });
  };

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || budgetError) {
      return;
    }
    onNext({
      budget_min: min,
      budget_max: max,
      currency,
      exchange_date: draft.date || null,
      exchange_type: draft.exchangeType,
    });
  }

  return (
    <form
      className={`${cardStyles.card} ${styles.rulesCard}`}
      onSubmit={submit}
      aria-busy={pending}
    >
      {heading}
      <section className={styles.ruleGroup} aria-labelledby="create-budget">
        <RuleHeading
          id="create-budget"
          icon={coins}
          title="Стоимость подарка"
          caption="Укажи примерный бюджет"
        />
        <div className={styles.budgets}>
          <label>
            <span aria-hidden="true">от</span>
            <input
              ref={budgetStart}
              aria-label="Минимальный бюджет"
              aria-invalid={invalidMin || inverted}
              aria-describedby={invalidMin || inverted ? budgetHint : undefined}
              inputMode="decimal"
              value={draft.min}
              onChange={(event) => update({ min: event.target.value })}
            />
            <span aria-hidden="true">{symbol}</span>
          </label>
          <label>
            <span aria-hidden="true">до</span>
            <input
              aria-label="Максимальный бюджет"
              aria-invalid={invalidMax || inverted}
              aria-describedby={invalidMax || inverted ? budgetHint : undefined}
              inputMode="decimal"
              value={draft.max}
              onChange={(event) => update({ max: event.target.value })}
            />
            <span aria-hidden="true">{symbol}</span>
          </label>
        </div>
        {budgetError && (
          <p className={styles.error} id={budgetHint} role="alert">
            {budgetError}
          </p>
        )}
      </section>
      <section className={styles.ruleGroup} aria-labelledby="create-date">
        <RuleHeading
          id="create-date"
          icon={date}
          title="Дата обмена"
          caption="Когда планируется вручение подарков?"
        />
        <label className={styles.dateFace}>
          <span aria-hidden="true">
            {draft.date
              ? dateFormat.format(new Date(draft.date)).replace(/\sг\.$/, '')
              : 'Выбрать дату'}
          </span>
          <img alt="" src={calendar} />
          <input
            type="date"
            aria-labelledby="create-date"
            value={draft.date}
            onChange={(event) => update({ date: event.target.value })}
          />
        </label>
      </section>
      <section className={styles.ruleGroup} role="radiogroup" aria-labelledby="create-exchange">
        <RuleHeading
          id="create-exchange"
          icon={gift}
          title="Способ вручения"
          caption="Как будете вручать подарки?"
        />
        {options.map(({ value, title, description }) => {
          const selected = draft.exchangeType === value;
          return (
            <label key={value} className={styles.choice} data-selected={selected}>
              <input
                type="radio"
                name="exchange-type"
                value={value}
                checked={selected}
                onChange={() => update({ exchangeType: value })}
                aria-label={title}
              />
              <ExchangeOptionArt value={value} />
              <span>
                <strong>{title}</strong>
                <small>{description}</small>
              </span>
              <img src={selected ? checked : unchecked} alt="" />
            </label>
          );
        })}
      </section>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      {error && canFixError && (
        <ActionButton
          variant="text"
          onClick={() => {
            onError('');
            budgetStart.current?.focus();
          }}
        >
          Исправить данные
        </ActionButton>
      )}
      {submitLabel ? (
        <ActionButton type="submit" disabled={pending || Boolean(budgetError)}>
          {submitLabel}
        </ActionButton>
      ) : (
        <NextButton
          disabled={Boolean(budgetError)}
          pendingLabel={pending ? 'Создаём…' : undefined}
        />
      )}
    </form>
  );
}
