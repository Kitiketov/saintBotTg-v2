import type { WishlistItemRequest } from '../../../entities/room';

export type GiftAttempt = { key: string; body: WishlistItemRequest; uploads: string[] };
