import createClient from 'openapi-fetch';

import { config } from '../config';
import type { paths } from './generated/schema';
import { sessionSignal } from './session';

export const api = createClient<paths>({
  baseUrl: config.apiBaseUrl,
  credentials: 'include',
  fetch: (request) => {
    const active = sessionSignal();
    active.throwIfAborted();
    return fetch(request, {
      signal: AbortSignal.any?.([request.signal, active]) ?? request.signal,
    });
  },
});
