import coins from '../../../../shared/assets/controls/coins.svg';
import date from '../../../../shared/assets/controls/date.svg';
import gift from '../../../../shared/assets/room/gift-32.svg';
import { exchangeTypeLabels, formatBudget, formatExchangeDate } from '../../lib/format';
import type { RoomRulesProps } from './model/types';
import styles from './room-rules.module.css';

export function RoomRules({ settings, brief = false }: RoomRulesProps) {
  const budget = formatBudget(settings);
  const eventDate = settings.exchange_date;
  const rows = [
    { icon: coins, label: brief ? 'Бюджет' : 'Стоимость подарка', value: budget },
    { icon: date, label: 'Дата обмена', value: eventDate ? formatExchangeDate(eventDate) : null },
    {
      icon: gift,
      label: 'Способ вручения',
      value: exchangeTypeLabels[settings.exchange_type],
    },
  ];
  return (
    <dl className={styles.rules}>
      {(brief ? rows.slice(0, 2) : rows)
        .filter(({ value }) => value !== null)
        .map(({ icon, label, value }) => (
          <div className={styles.rule} key={label}>
            <img src={icon} alt="" />
            <div>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          </div>
        ))}
    </dl>
  );
}
