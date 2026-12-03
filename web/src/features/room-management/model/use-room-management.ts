import { useQueryClient } from '@tanstack/react-query';

import type { Invitation, Membership, UpdateRoomRequest } from '../../../entities/room';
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
  async function cacheInvitation(invitation: Invitation | null) {
    const queryKey = roomKeys.invitation(id);
    await client.cancelQueries({ queryKey, exact: true });
    client.setQueryData(queryKey, invitation);
  }
  return {
    async cancel() {
      await updateRoomCache(client, await cancelRoom(id));
    },
    async rotate() {
      const invitation = await rotateInvitation(id);
      await cacheInvitation(invitation);
    },
    async revoke() {
      await revokeInvitation(id);
      await cacheInvitation(null);
    },
    async leave() {
      await leaveRoom(id);
      void client.invalidateQueries({ queryKey: roomKeys.lists });
    },
    async removeMember(member_id: string) {
      await deleteMember(id, member_id);
      await refreshRoomCache(client, id, { members: true });
    },
    async changeRole(member_id: string, role: Membership['role']) {
      await setAdminRole(id, member_id, role);
      await refreshRoomCache(client, id, { members: true });
    },
    async saveSettings(body: UpdateRoomRequest) {
      await updateRoomCache(client, await updateSettings(id, body));
    },
  };
}
