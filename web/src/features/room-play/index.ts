import { useQueryClient } from '@tanstack/react-query';

import { refreshRoomCache, roomKeys, updateRoomCache } from '../../entities/room';
import { api, ApiError, apiData } from '../../shared/api';
import type { components } from '../../shared/api';

type Schema = components['schemas'];

export function useRoomActions(id: string) {
  const client = useQueryClient();
  const params = { path: { room_id: id } };
  const refresh = (members = false) => refreshRoomCache(client, id, members);

  return {
    async start() {
      const room = await apiData(api.POST('/api/v1/rooms/{room_id}/draw', { params }));
      updateRoomCache(client, room);
      return room;
    },
    async complete() {
      updateRoomCache(client, await apiData(api.POST('/api/v1/rooms/{room_id}/complete', { params })));
    },
    async cancel() {
      updateRoomCache(client, await apiData(api.POST('/api/v1/rooms/{room_id}/cancel', { params })));
    },
    async rotate() {
      const invitation = await apiData(api.POST('/api/v1/rooms/{room_id}/invitation/rotate', { params }));
      client.setQueryData(roomKeys.invitation(id), invitation);
    },
    async revoke() {
      await apiData(api.DELETE('/api/v1/rooms/{room_id}/invitation', { params }));
      client.setQueryData(roomKeys.invitation(id), null);
    },
    async leave() {
      await apiData(api.POST('/api/v1/rooms/{room_id}/leave', { params }));
      void client.invalidateQueries({ queryKey: roomKeys.lists });
    },
    async setParticipation(participates: boolean) {
      await apiData(api.PATCH('/api/v1/rooms/{room_id}/participation', { params, body: { participates } }));
      await refresh(true);
    },
    async reveal() {
      const recipient = await apiData(api.POST('/api/v1/rooms/{room_id}/assignment/reveal', { params }));
      client.setQueryData(roomKeys.recipient(id), recipient);
      client.setQueryData<Schema['RoomDetail']>(roomKeys.detail(id), (room) => room?.assignment
        ? { ...room, assignment: { ...room.assignment, revealed: true } }
        : room);
    },
    async removeMember(member_id: string) {
      await apiData(api.DELETE('/api/v1/rooms/{room_id}/members/{member_id}', {
        params: { path: { room_id: id, member_id } },
      }));
      await refresh(true);
    },
    async changeRole(member_id: string, role: Schema['Membership']['role']) {
      const params = { path: { room_id: id, member_id } };
      if (role === 'admin') await apiData(api.PUT('/api/v1/rooms/{room_id}/admins/{member_id}', { params }));
      else await apiData(api.DELETE('/api/v1/rooms/{room_id}/admins/{member_id}', { params }));
      await refresh(true);
    },
    async saveSettings(body: Schema['UpdateRoomRequest']) {
      updateRoomCache(client, await apiData(api.PATCH('/api/v1/rooms/{room_id}', { params, body })));
    },
    async markReady(ready: boolean) {
      await apiData(api.PUT('/api/v1/rooms/{room_id}/assignment/gift-ready', { params, body: { ready } }));
      await refresh();
    },
    async remind() {
      try {
        await apiData(api.POST('/api/v1/rooms/{room_id}/reminders', { params }));
        return 'Напоминание поставлено в очередь.';
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 429) throw error;
        const remaining = error.retryAfterSeconds ?? 900;
        const wait = remaining < 60 ? `${Math.max(1, remaining)} сек.` : `${Math.ceil(remaining / 60)} мин.`;
        return 'Для этой комнаты уже поставили напоминание. Повтори через ' + wait;
      }
    },
  };
}
