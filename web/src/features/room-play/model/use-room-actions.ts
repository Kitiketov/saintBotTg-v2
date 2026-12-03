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

  return {
    async start() {
      const room = await drawRoom(id);
      await updateRoomCache(client, room);
      return room;
    },
    async complete() {
      await updateRoomCache(client, await completeRoom(id));
    },
    async setParticipation(participates: boolean) {
      await patchParticipation(id, participates);
      await refreshRoomCache(client, id, { members: true, lists: true });
    },
    async reveal() {
      const recipient = await revealRecipient(id);
      await Promise.all([
        client.cancelQueries({ queryKey: roomKeys.recipient(id), exact: true }),
        client.cancelQueries({ queryKey: roomKeys.detail(id), exact: true }),
      ]);
      client.setQueryData(roomKeys.recipient(id), recipient);
      client.setQueryData<RoomDetail>(roomKeys.detail(id), (room) =>
        room?.assignment ? { ...room, assignment: { ...room.assignment, revealed: true } } : room,
      );
    },
    async markReady(ready: boolean) {
      await updateGiftReady(id, ready);
      await Promise.all([
        refreshRoomCache(client, id),
        client.invalidateQueries({ queryKey: roomKeys.recipient(id), exact: true }),
      ]);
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
