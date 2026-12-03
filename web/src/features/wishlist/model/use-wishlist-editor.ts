import { useRef, useState } from 'react';

import type { WishlistItem, WishlistPatch } from '../../../entities/wishlist';
import { useSaveWishlistComment } from './use-save-wishlist-comment';
import type { SelectedGift } from './types';
import { useGiftActions } from './use-gift-actions';

export function useWishlistEditor(id: string) {
  const gifts = useGiftActions(id);
  const [draft, setDraft] = useState<string>();
  const [selectedGift, setSelectedGift] = useState<SelectedGift>();
  const giftBusy = useRef(false);
  const { mutateAsync } = useSaveWishlistComment();
  async function saveComment(body: WishlistPatch) {
    await mutateAsync({ roomId: id, body });
    setDraft(undefined);
  }

  function resetGift() {
    gifts.reset();
    setSelectedGift(undefined);
  }

  function openGift(item?: WishlistItem) {
    setSelectedGift({ item });
  }

  return {
    saveComment,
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
  };
}
