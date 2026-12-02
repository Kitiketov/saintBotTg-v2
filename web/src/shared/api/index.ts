import createClient from 'openapi-fetch';

import { config } from '../config';
import type { paths } from './generated/schema';

export const api = createClient<paths>({
  baseUrl: config.apiBaseUrl,
  credentials: 'include',
});

export type { components } from './generated/schema';
