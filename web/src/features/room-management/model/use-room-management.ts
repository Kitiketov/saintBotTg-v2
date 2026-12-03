import { useQueryClient } from '@tanstack/react-query';

import type { Membership, UpdateRoomRequest } from '../../../entities/room';
import { refreshRoomCache, roomKeys, updateRoomCache } from '../../../entities/room';
import {
  cancelRoom,
  deleteMember,
  leaveRoom,
  revokeInvitation,
  rotateInvitation,
  setAdminRole,
  updateSettings,
} from '../api/room-management';

export function useRoomManagement(id: string) {
  const client = useQueryClient();
  return {
    async cancel() {
      updateRoomCache(client, await cancelRoom(id));
    },
    async rotate() {
      const invitation = await rotateInvitation(id);
      client.setQueryData(roomKeys.invitation(id), invitation);
    },
    async revoke() {
      await revokeInvitation(id);
      client.setQueryData(roomKeys.invitation(id), null);
    },
    async leave() {
      await leaveRoom(id);
      void client.invalidateQueries({ queryKey: roomKeys.lists });
    },
    async removeMember(member_id: string) {
      await deleteMember(id, member_id);
      await refreshRoomCache(client, id, true);
    },
    async changeRole(member_id: string, role: Membership['role']) {
      await setAdminRole(id, member_id, role);
      await refreshRoomCache(client, id, true);
    },
    async saveSettings(body: UpdateRoomRequest) {
      updateRoomCache(client, await updateSettings(id, body));
    },
  };
}
