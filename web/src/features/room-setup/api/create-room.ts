import type { CreateRoomRequest } from '../../../entities/room';
import { api, apiData } from '../../../shared/api';

export function requestCreateRoom(body: CreateRoomRequest, key: string, signal: AbortSignal) {
  return apiData(
    api.POST('/api/v1/rooms', { params: { header: { 'Idempotency-Key': key } }, body, signal }),
  );
}
