import type { WishlistItemRequest, WishlistPatch } from '../../../entities/wishlist';
import { api, apiData } from '../../../shared/api';

export async function saveWishlistComment(id: string, body: WishlistPatch) {
  return apiData(
    api.PATCH('/api/v1/rooms/{room_id}/wishlist/me', { params: { path: { room_id: id } }, body }),
  );
}

export function patchGift(itemId: string, body: WishlistItemRequest, signal: AbortSignal) {
  return apiData(
    api.PATCH('/api/v1/wishlist/items/{item_id}', {
      params: { path: { item_id: itemId } },
      body,
      signal,
    }),
  );
}

export function createGift(
  roomId: string,
  key: string,
  body: WishlistItemRequest,
  signal: AbortSignal,
) {
  return apiData(
    api.POST('/api/v1/rooms/{room_id}/wishlist/items', {
      params: { path: { room_id: roomId }, header: { 'Idempotency-Key': key } },
      body,
      signal,
    }),
  );
}

export function deleteGift(itemId: string) {
  return apiData(
    api.DELETE('/api/v1/wishlist/items/{item_id}', { params: { path: { item_id: itemId } } }),
  );
}
