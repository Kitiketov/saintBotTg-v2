import { api, apiData } from '../../../shared/api';

export function joinRoom(code: string) {
  return apiData(api.POST('/api/v1/rooms/join', { body: { code } }));
}
