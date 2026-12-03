import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRef, useState } from 'react';

import type { WishlistItem, WishlistPatch } from '../../../entities/room';
import { refreshRoomCache, roomKeys } from '../../../entities/room';
import { saveWishlistComment } from '../api/wishlist';
import type { SelectedGift } from './types';
import { useGiftActions } from './use-gift-actions';

export function useWishlistEditor(id: string) {
  const client = useQueryClient();
  const gifts = useGiftActions(id);
  const [draft, setDraft] = useState<string>();
  const [selectedGift, setSelectedGift] = useState<SelectedGift>();
  const giftBusy = useRef(false);
  const comment = useMutation({
    mutationFn: (body: WishlistPatch) => saveWishlistComment(id, body),
    onSuccess: (next) => {
      client.setQueryData(roomKeys.wishlist(id), next);
      setDraft(undefined);
    },
  });

  function resetGift() {
    gifts.reset();
    setSelectedGift(undefined);
  }

  function openGift(item?: WishlistItem) {
    setSelectedGift({ item });
  }

  return {
    comment,
    draft,
    setDraft,
    isGiftPending: () => giftBusy.current,
    setGiftPending: (pending: boolean) => {
      giftBusy.current = pending;
    },
    gifts,
    resetGift,
    openGift,
    selectedGift,
    refresh: () => refreshRoomCache(client, id),
  };
}
