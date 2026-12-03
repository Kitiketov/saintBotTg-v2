import type { WishlistItem, WishlistItemRequest, WishlistPatch } from '../../../entities/wishlist';

export type GiftAttempt = { key: string; body: WishlistItemRequest; uploads: string[] };

export type SelectedGift = { item?: WishlistItem };

export type SaveWishlistCommentInput = { roomId: string; body: WishlistPatch };
