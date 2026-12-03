import { queryOptions } from '@tanstack/react-query';
import type { QueryClient } from '@tanstack/react-query';

import { api, ApiError, apiData } from '../../shared/api';
import type { components } from '../../shared/api';

type Schema = components['schemas'];
export type RoomScope = 'active' | 'history';
export const roomKeys = {
  lists: ['rooms'] as const,
  list: (scope: RoomScope) => ['rooms', scope] as const,
  detail: (id: string) => ['room', id] as const,
  invitation: (id: string) => ['invitation', id] as const,
  preview: (code: string) => ['invitation-preview', code] as const,
  wishlist: (id: string) => ['wishlist', id] as const,
  members: (id: string) => ['members', id] as const,
  recipient: (id: string) => ['recipient', id] as const,
};

const params = (id: string) => ({ path: { room_id: id } });

export function joinRoom(code: string) {
  return apiData(api.POST('/api/v1/rooms/join', { body: { code } }));
}

export async function fetchRoomList(scope: RoomScope, offset: number, limit: number, signal: AbortSignal) {
  return apiData(api.GET('/api/v1/rooms', { params: { query: { scope, offset, limit } }, signal }));
}

export async function fetchInvitation(id: string, signal?: AbortSignal) {
  try {
    return await apiData(api.GET('/api/v1/rooms/{room_id}/invitation', { params: params(id), signal }));
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export const roomQueries = {
  detail: (id: string) => queryOptions({
    queryKey: roomKeys.detail(id),
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}', { params: params(id), signal })),
  }),
  invitation: (id: string) => queryOptions({
    queryKey: roomKeys.invitation(id),
    queryFn: ({ signal }) => fetchInvitation(id, signal),
    retry: false,
    staleTime: 30_000,
  }),
  preview: (code: string) => queryOptions({
    queryKey: roomKeys.preview(code), retry: false, gcTime: 0,
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/invitations/{code}/preview', {
      params: { path: { code } }, signal,
    })),
  }),
  wishlist: (id: string) => queryOptions({
    queryKey: roomKeys.wishlist(id),
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}/wishlist/me', { params: params(id), signal })),
  }),
  members: (id: string) => queryOptions({
    queryKey: roomKeys.members(id),
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}/members', { params: params(id), signal })),
  }),
  recipient: (id: string) => queryOptions({
    queryKey: roomKeys.recipient(id),
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}/assignment/recipient', { params: params(id), signal })),
  }),
};

export function updateRoomCache(client: QueryClient, room: Schema['RoomDetail']) {
  client.setQueryData(roomKeys.detail(room.id), room);
  void client.invalidateQueries({ queryKey: roomKeys.lists });
}

export async function refreshRoomCache(client: QueryClient, id: string, members = false) {
  await Promise.all([
    client.invalidateQueries({ queryKey: roomKeys.detail(id) }),
    ...(members ? [client.invalidateQueries({ queryKey: roomKeys.members(id) })] : []),
  ]);
}
