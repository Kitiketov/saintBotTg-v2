import type { WishlistItem, WishlistItemRequest } from '../../../entities/room';

export type GiftAttempt = { key: string; body: WishlistItemRequest; uploads: string[] };

export type SelectedGift = { item?: WishlistItem };
