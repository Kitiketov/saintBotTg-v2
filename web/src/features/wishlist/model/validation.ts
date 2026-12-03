export const MAX_WISHLIST_COMMENT = 200;
export const MAX_GIFT_PHOTOS = 5;
export const wishlistCommentTooLong = (value: string) =>
  Array.from(value).length > MAX_WISHLIST_COMMENT;
