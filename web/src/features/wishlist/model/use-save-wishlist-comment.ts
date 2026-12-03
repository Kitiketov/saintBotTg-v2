import { useMutation, useQueryClient } from '@tanstack/react-query';

import { refreshRoomCache } from '../../../entities/room';
import { wishlistKey } from '../../../entities/wishlist';
import { saveWishlistComment } from '../api/wishlist';
import type { SaveWishlistCommentInput } from './types';

export function useSaveWishlistComment() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ roomId, body }: SaveWishlistCommentInput) => saveWishlistComment(roomId, body),
    onSuccess: async (wishlist, { roomId }) => {
      const queryKey = wishlistKey(roomId);
      await client.cancelQueries({ queryKey, exact: true });
      client.setQueryData(queryKey, wishlist);
      void refreshRoomCache(client, roomId, { members: true, lists: true });
    },
  });
}
