import { api, apiData, ApiError } from '../../../shared/api';
import type { RoomScope } from '../model/types';

const params = (id: string) => ({ path: { room_id: id } });

export async function fetchRoomList(
  scope: RoomScope,
  offset: number,
  limit: number,
  signal: AbortSignal,
) {
  return apiData(api.GET('/api/v1/rooms', { params: { query: { scope, offset, limit } }, signal }));
}

export async function fetchInvitation(id: string, signal?: AbortSignal) {
  try {
    return await apiData(
      api.GET('/api/v1/rooms/{room_id}/invitation', { params: params(id), signal }),
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return null;
    }
    throw error;
  }
}

export function fetchRoom(id: string, signal?: AbortSignal) {
  return apiData(api.GET('/api/v1/rooms/{room_id}', { params: params(id), signal }));
}

export function fetchInvitationPreview(code: string, signal?: AbortSignal) {
  return apiData(
    api.GET('/api/v1/invitations/{code}/preview', { params: { path: { code } }, signal }),
  );
}

export function fetchWishlist(id: string, signal?: AbortSignal) {
  return apiData(api.GET('/api/v1/rooms/{room_id}/wishlist/me', { params: params(id), signal }));
}

export function fetchMembers(id: string, signal?: AbortSignal) {
  return apiData(api.GET('/api/v1/rooms/{room_id}/members', { params: params(id), signal }));
}

export function fetchRecipient(id: string, signal?: AbortSignal) {
  return apiData(
    api.GET('/api/v1/rooms/{room_id}/assignment/recipient', { params: params(id), signal }),
  );
}
