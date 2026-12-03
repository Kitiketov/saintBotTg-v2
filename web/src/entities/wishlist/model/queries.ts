import { queryOptions } from '@tanstack/react-query';

import { fetchWishlist } from '../api/wishlist';

export const wishlistKey = (roomId: string) => ['wishlist', roomId] as const;

export const wishlistQuery = (roomId: string) =>
  queryOptions({
    queryKey: wishlistKey(roomId),
    queryFn: ({ signal }) => fetchWishlist(roomId, signal),
  });
