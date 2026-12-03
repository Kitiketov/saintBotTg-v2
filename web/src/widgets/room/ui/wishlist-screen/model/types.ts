import type { Wishlist, WishlistItem, WishlistPatch } from '../../../../../entities/room';

export type WishlistScreenProps = {
  roomName: string;
  items: Wishlist['items'];
  comment: string;
  onCommentChange: (value: string) => void;
  onSave: (patch: WishlistPatch) => void;
  onAdd: () => void;
  onEdit: (item: WishlistItem) => void;
  onBack: () => void;
  pending?: boolean;
};
