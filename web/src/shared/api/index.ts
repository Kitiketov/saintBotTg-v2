import createClient from 'openapi-fetch';

import { config } from '../config';
import type { paths } from './generated/schema';
import { confirmSession, expireSession, sessionSignal, sessionVersion } from './session';

export const api = createClient<paths>({
  baseUrl: config.apiBaseUrl,
  credentials: 'include',
  fetch: (request) => {
    const active = sessionSignal();
    active.throwIfAborted();
    return fetch(request, { signal: AbortSignal.any?.([request.signal, active]) ?? request.signal });
  },
});

export type { components } from './generated/schema';
export { retrySession, sessionRecoveryPaused, sessionSignal, sessionVersion, subscribeToSession } from './session';

export class ApiError extends Error {
  constructor(
    public readonly status: number, public readonly code?: string, public readonly retryAfterSeconds?: number,
  ) {
    super('API request failed (' + status + ')');
  }
}

type Result<T> = { data?: T; error?: unknown; response: Response };

export async function apiData<T>(request: Promise<Result<T>>, protectedRequest = true): Promise<T> {
  const version = sessionVersion();
  const result = await request;
  if (protectedRequest && version !== sessionVersion()) throw new ApiError(401);
  if (!result.response.ok) {
    if (protectedRequest && result.response.status === 401) expireSession(version);
    const error = result.error;
    const code = error && typeof error === 'object' && 'code' in error && typeof error.code === 'string'
      ? error.code : undefined;
    const retryAfter = result.response.headers.get('Retry-After');
    throw new ApiError(result.response.status, code, retryAfter && /^\d+$/.test(retryAfter) ? Number(retryAfter) : undefined);
  }
  if (protectedRequest) confirmSession(version);
  return result.data as T;
}

export function apiMessage(error: unknown, fallback = 'Не удалось выполнить действие. Попробуй ещё раз.') {
  if (!(error instanceof ApiError)) return fallback;
  if (error.status === 401) return 'Сессия истекла. Открой приложение снова в Telegram.';
  if (error.status === 403) return 'Это действие тебе недоступно.';
  if (error.status === 429) return 'Слишком много запросов. Попробуй немного позже.';
  if (error.status === 413) return error.code === 'request_too_large' ? 'Данные слишком объёмные.' : 'Файл слишком большой.';
  if (error.status === 415) return 'Этот формат фото не поддерживается.';
  return fallback;
}
