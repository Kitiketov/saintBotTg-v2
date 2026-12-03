import type { Membership, UpdateRoomRequest } from '../../../entities/room';
import { api, apiData } from '../../../shared/api';

export function cancelRoom(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/cancel', { params }));
}

export function rotateInvitation(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/invitation/rotate', { params }));
}

export function revokeInvitation(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.DELETE('/api/v1/rooms/{room_id}/invitation', { params }));
}

export function leaveRoom(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/leave', { params }));
}

export function deleteMember(id: string, memberId: string) {
  return apiData(
    api.DELETE('/api/v1/rooms/{room_id}/members/{member_id}', {
      params: { path: { room_id: id, member_id: memberId } },
    }),
  );
}

export function updateSettings(id: string, body: UpdateRoomRequest) {
  const params = { path: { room_id: id } };
  return apiData(api.PATCH('/api/v1/rooms/{room_id}', { params, body }));
}

export function setAdminRole(id: string, memberId: string, role: Membership['role']) {
  const params = { path: { room_id: id, member_id: memberId } };
  if (role === 'admin') {
    return apiData(api.PUT('/api/v1/rooms/{room_id}/admins/{member_id}', { params }));
  }
  return apiData(api.DELETE('/api/v1/rooms/{room_id}/admins/{member_id}', { params }));
}
