import { useRef } from 'react';
import { useQueryClient } from '@tanstack/react-query';

import { fetchInvitation, roomKeys, updateRoomCache } from '../../entities/room';
import { api, ApiError, apiData, sessionSignal } from '../../shared/api';
import type { components } from '../../shared/api';

export function useCreateRoom() {
  const client = useQueryClient();
  const roomId = useRef<string>(undefined);
  const keys = useRef(new Map<string, string>());

  async function createRoom(body: components['schemas']['CreateRoomRequest']) {
    const signal = sessionSignal();
    if (!roomId.current) {
      const draft = JSON.stringify(body);
      const key = keys.current.get(draft) ?? crypto.randomUUID();
      keys.current.set(draft, key);
      const room = await apiData(api.POST('/api/v1/rooms', {
        params: { header: { 'Idempotency-Key': key } }, body, signal,
      }));
      roomId.current = room.id;
      keys.current.clear();
      updateRoomCache(client, room);
    }

    try {
      signal.throwIfAborted();
      const invitation = await fetchInvitation(roomId.current, signal);
      client.setQueryData(roomKeys.invitation(roomId.current), invitation);
      return invitation;
    } catch (error) {
      if (error instanceof ApiError && [403, 503].includes(error.status)) return null;
      throw error;
    }
  }

  return { createRoom, getRoomId: () => roomId.current };
}
