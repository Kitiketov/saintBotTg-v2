import { ApiError } from './errors';
import type { Result } from './model/types';
import { confirmSession, expireSession, sessionVersion } from './session';

export async function apiData<T>(request: Promise<Result<T>>, protectedRequest = true): Promise<T> {
  const version = sessionVersion();
  const result = await request;
  if (protectedRequest && version !== sessionVersion()) {
    throw new ApiError(401);
  }
  if (!result.response.ok) {
    if (protectedRequest && result.response.status === 401) {
      expireSession(version);
    }
    const error = result.error;
    const code =
      error && typeof error === 'object' && 'code' in error && typeof error.code === 'string'
        ? error.code
        : undefined;
    const retryAfter = result.response.headers.get('Retry-After');
    throw new ApiError(
      result.response.status,
      code,
      retryAfter && /^\d+$/.test(retryAfter) ? Number(retryAfter) : undefined,
    );
  }
  if (protectedRequest) {
    confirmSession(version);
  }
  return result.data as T;
}
