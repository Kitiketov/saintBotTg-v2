import type { RoomSettings } from '../model/types';

export const MAX_ROOM_NAME_LENGTH = 15;

export function isRoomNameValid(value: string) {
  const length = Array.from(value.trim()).length;
  return length > 0 && length <= MAX_ROOM_NAME_LENGTH;
}

export const exchangeTypeLabels = {
  together: 'Вручить на встрече',
  secret: 'Подложить подарок',
} satisfies Record<RoomSettings['exchange_type'], string>;

const numberFormat = new Intl.NumberFormat('ru-RU', { useGrouping: true });
const plural = new Intl.PluralRules('ru');
const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});

export function formatBudget(settings: RoomSettings) {
  const { budget_min: min, budget_max: max, currency } = settings;
  if (min == null && max == null) {
    return null;
  }
  const amount =
    min == null
      ? `до ${numberFormat.format(Number(max))}`
      : max == null
        ? `от ${numberFormat.format(Number(min))}`
        : `${numberFormat.format(min)}–${numberFormat.format(max)}`;
  if (!currency) {
    return amount;
  }
  const currencyFormat = new Intl.NumberFormat('ru-RU', { style: 'currency', currency });
  const symbol = currencyFormat.formatToParts(0).find((part) => part.type === 'currency');
  return `${amount} ${symbol?.value ?? currency}`;
}

export function formatExchangeDate(value: string) {
  return dateFormat.format(new Date(value)).replace(/\sг\.$/, '');
}

export function formatParticipantCount(count: number) {
  const form = plural.select(count);
  if (form === 'one') {
    return `${count} участник`;
  }
  if (form === 'few') {
    return `${count} участника`;
  }
  return `${count} участников`;
}

export function formatPlayerCount(count: number) {
  const form = plural.select(count);
  if (form === 'one') {
    return `${count} игрок`;
  }
  if (form === 'few') {
    return `${count} игрока`;
  }
  return `${count} игроков`;
}
