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
