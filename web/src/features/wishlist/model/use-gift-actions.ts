import { useQueryClient } from '@tanstack/react-query';
import { useRef } from 'react';

import type { Wishlist, WishlistItem, WishlistItemRequest } from '../../../entities/wishlist';
import { refreshRoomCache } from '../../../entities/room';
import { wishlistKey } from '../../../entities/wishlist';
import { ApiError, sessionSignal } from '../../../shared/api';
import { createGift, deleteGift, patchGift } from '../api/wishlist';
import { discardPhotos, uploadPhotos } from './photos';
import type { GiftAttempt } from './types';

export function useGiftActions(roomId: string) {
  const client = useQueryClient();
  const attempts = useRef(new Map<string, GiftAttempt>());
  const key = wishlistKey(roomId);

  function refreshRoom() {
    void refreshRoomCache(client, roomId, { members: true, lists: true });
  }

  return {
    reset() {
      attempts.current.clear();
    },
    async save(
      editedId: string | undefined,
      body: WishlistItemRequest,
      files: ReadonlyMap<string, File>,
    ) {
      const signal = sessionSignal();
      const draft = JSON.stringify([editedId, body]);
      let attempt = attempts.current.get(draft);
      if (!attempt) {
        const uploads: string[] = [];
        try {
          const payload =
            body.media_ids === undefined
              ? body
              : {
                  ...body,
                  media_ids: await uploadPhotos(body.media_ids, files, uploads, signal),
                };
          attempt = { key: crypto.randomUUID(), body: payload, uploads };
          attempts.current.set(draft, attempt);
        } catch (error) {
          await discardPhotos(uploads, signal);
          throw error;
        }
      }

      let item: WishlistItem;
      try {
        signal.throwIfAborted();
        item = editedId
          ? await patchGift(editedId, attempt.body, signal)
          : await createGift(roomId, attempt.key, attempt.body, signal);
      } catch (error) {
        // A failure without a definitive response can follow a committed write.
        if (
          error instanceof ApiError &&
          error.status >= 400 &&
          error.status < 500 &&
          error.status !== 408
        ) {
          attempts.current.delete(draft);
          await discardPhotos(attempt.uploads, signal);
        }
        throw error;
      }
      attempts.current.delete(draft);
      await client.cancelQueries({ queryKey: key, exact: true });
      client.setQueryData<Wishlist>(
        key,
        (current) =>
          current && {
            ...current,
            items: current.items.some(({ id }) => id === item.id)
              ? current.items.map((old) => (old.id === item.id ? item : old))
              : [...current.items, item],
          },
      );
      refreshRoom();
    },
    async remove(itemId: string) {
      await deleteGift(itemId);
      await client.cancelQueries({ queryKey: key, exact: true });
      client.setQueryData<Wishlist>(
        key,
        (current) =>
          current && {
            ...current,
            items: current.items.filter(({ id }) => id !== itemId),
          },
      );
      refreshRoom();
    },
  };
}
