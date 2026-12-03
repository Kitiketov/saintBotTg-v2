import { useRef } from 'react';
import { useQueryClient } from '@tanstack/react-query';

import { refreshRoomCache, roomKeys } from '../../entities/room';
import { api, ApiError, apiData, sessionSignal } from '../../shared/api';
import type { components } from '../../shared/api';
import { uploadPhotos, discardPhotos } from './photos';

type Schema = components['schemas'];
type GiftRequest = Schema['WishlistItemRequest'];
type GiftAttempt = { key: string; body: GiftRequest; uploads: string[] };

export async function saveWishlistComment(id: string, body: Schema['WishlistPatch']) {
  return apiData(api.PATCH('/api/v1/rooms/{room_id}/wishlist/me', { params: { path: { room_id: id } }, body }));
}

export function useGiftActions(roomId: string) {
  const client = useQueryClient();
  const attempts = useRef(new Map<string, GiftAttempt>());
  const key = roomKeys.wishlist(roomId);

  return {
    reset() { attempts.current.clear(); },
    async save(editedId: string | undefined, body: GiftRequest, files: ReadonlyMap<string, File>) {
      const signal = sessionSignal();
      const draft = JSON.stringify([editedId, body]);
      let attempt = attempts.current.get(draft);
      if (!attempt) {
        const uploads: string[] = [];
        try {
          const media_ids = await uploadPhotos(body.media_ids ?? [], files, uploads, signal);
          attempt = { key: crypto.randomUUID(), body: { ...body, media_ids }, uploads };
          attempts.current.set(draft, attempt);
        } catch (error) {
          await discardPhotos(uploads, signal);
          throw error;
        }
      }

      let item: Schema['WishlistItem'];
      try {
        signal.throwIfAborted();
        item = editedId
          ? await apiData(api.PATCH('/api/v1/wishlist/items/{item_id}', {
            params: { path: { item_id: editedId } }, body: attempt.body, signal,
          }))
          : await apiData(api.POST('/api/v1/rooms/{room_id}/wishlist/items', {
            params: { path: { room_id: roomId }, header: { 'Idempotency-Key': attempt.key } }, body: attempt.body, signal,
          }));
      } catch (error) {
        // A failure without a definitive response can follow a committed write.
        if (error instanceof ApiError && error.status >= 400 && error.status < 500 && error.status !== 408) {
          attempts.current.delete(draft);
          await discardPhotos(attempt.uploads, signal);
        }
        throw error;
      }
      attempts.current.delete(draft);
      client.setQueryData<Schema['Wishlist']>(key, (current) => current && ({
        ...current,
        items: current.items.some(({ id }) => id === item.id)
          ? current.items.map((old) => old.id === item.id ? item : old) : [...current.items, item],
      }));
      void refreshRoomCache(client, roomId);
    },
    async remove(itemId: string) {
      await apiData(api.DELETE('/api/v1/wishlist/items/{item_id}', { params: { path: { item_id: itemId } } }));
      client.setQueryData<Schema['Wishlist']>(key, (current) => current && ({
        ...current, items: current.items.filter(({ id }) => id !== itemId),
      }));
      void refreshRoomCache(client, roomId);
    },
  };
}
