export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code?: string,
    public readonly retryAfterSeconds?: number,
  ) {
    super('API request failed (' + status + ')');
  }
}

export function apiMessage(
  error: unknown,
  fallback = 'Не удалось выполнить действие. Попробуй ещё раз.',
) {
  if (!(error instanceof ApiError)) {
    return fallback;
  }
  if (error.code === 'created_rooms_full') {
    return 'У тебя уже 10 созданных открытых комнат. Закрой одну из них.';
  }
  if (error.code === 'room_full') {
    return 'В этой комнате больше нет свободных мест.';
  }
  if (error.code === 'wishlist_full') {
    return 'Вишлист заполнен. Удали один подарок, чтобы добавить новый.';
  }
  if (error.status === 401) {
    return 'Сессия истекла. Открой приложение снова в Telegram.';
  }
  if (error.status === 403) {
    return 'Это действие тебе недоступно.';
  }
  if (error.status === 429) {
    return 'Слишком много запросов. Попробуй немного позже.';
  }
  if (error.status === 413) {
    return error.code === 'request_too_large'
      ? 'Данные слишком объёмные.'
      : 'Файл слишком большой.';
  }
  if (error.status === 415) {
    return 'Этот формат фото не поддерживается.';
  }
  return fallback;
}
