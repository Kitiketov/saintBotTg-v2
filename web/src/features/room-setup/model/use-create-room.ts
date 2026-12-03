import { useQueryClient } from '@tanstack/react-query';
import { useRef } from 'react';

import type { CreateRoomRequest } from '../../../entities/room';
import { fetchInvitation, roomKeys, updateRoomCache } from '../../../entities/room';
import { ApiError, sessionSignal } from '../../../shared/api';
import { requestCreateRoom } from '../api/create-room';

export function useCreateRoom() {
  const client = useQueryClient();
  const roomId = useRef<string>(undefined);
  const keys = useRef(new Map<string, string>());

  async function createRoom(body: CreateRoomRequest) {
    const signal = sessionSignal();
    if (!roomId.current) {
      const draft = JSON.stringify(body);
      const key = keys.current.get(draft) ?? crypto.randomUUID();
      keys.current.set(draft, key);
      const room = await requestCreateRoom(body, key, signal);
      roomId.current = room.id;
      keys.current.clear();
      await updateRoomCache(client, room);
    }

    try {
      signal.throwIfAborted();
      const invitation = await fetchInvitation(roomId.current, signal);
      client.setQueryData(roomKeys.invitation(roomId.current), invitation);
      return invitation;
    } catch (error) {
      if (error instanceof ApiError && [403, 503].includes(error.status)) {
        return null;
      }
      throw error;
    }
  }

  return { createRoom, getRoomId: () => roomId.current };
}
