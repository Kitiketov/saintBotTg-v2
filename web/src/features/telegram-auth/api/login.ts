import { api, apiData } from '../../../shared/api';

export function loginTelegram(initData: string) {
  return apiData(api.POST('/api/v1/auth/telegram', { body: { init_data: initData } }), false);
}
