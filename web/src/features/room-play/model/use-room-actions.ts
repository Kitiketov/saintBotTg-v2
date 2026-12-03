import { useQueryClient } from '@tanstack/react-query';

import type { RoomDetail } from '../../../entities/room';
import { refreshRoomCache, roomKeys, updateRoomCache } from '../../../entities/room';
import { ApiError } from '../../../shared/api';
import {
  completeRoom,
  drawRoom,
  patchParticipation,
  queueReminder,
  revealRecipient,
  updateGiftReady,
} from '../api/play';

export function useRoomActions(id: string) {
  const client = useQueryClient();
  const refresh = (members = false) => refreshRoomCache(client, id, members);

  return {
    async start() {
      const room = await drawRoom(id);
      updateRoomCache(client, room);
      return room;
    },
    async complete() {
      updateRoomCache(client, await completeRoom(id));
    },
    async setParticipation(participates: boolean) {
      await patchParticipation(id, participates);
      await refresh(true);
    },
    async reveal() {
      const recipient = await revealRecipient(id);
      client.setQueryData(roomKeys.recipient(id), recipient);
      client.setQueryData<RoomDetail>(roomKeys.detail(id), (room) =>
        room?.assignment ? { ...room, assignment: { ...room.assignment, revealed: true } } : room,
      );
    },
    async markReady(ready: boolean) {
      await updateGiftReady(id, ready);
      await refresh();
    },
    async remind() {
      try {
        await queueReminder(id);
        return 'Напоминание поставлено в очередь.';
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 429) {
          throw error;
        }
        const remaining = error.retryAfterSeconds ?? 900;
        const wait =
          remaining < 60 ? `${Math.max(1, remaining)} сек.` : `${Math.ceil(remaining / 60)} мин.`;
        return 'Для этой комнаты уже поставили напоминание. Повтори через ' + wait;
      }
    },
  };
}
