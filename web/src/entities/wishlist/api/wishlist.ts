import { api, apiData } from '../../../shared/api';

export function fetchWishlist(roomId: string, signal?: AbortSignal) {
  return apiData(
    api.GET('/api/v1/rooms/{room_id}/wishlist/me', {
      params: { path: { room_id: roomId } },
      signal,
    }),
  );
}
