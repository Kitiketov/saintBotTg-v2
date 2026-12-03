import type { WishlistItem, WishlistItemRequest } from '../../../entities/wishlist';

export type GiftEditorProps = {
  item?: WishlistItem;
  onSave: (request: WishlistItemRequest, files: ReadonlyMap<string, File>) => void | Promise<void>;
  onDelete: () => void | Promise<void>;
  onClose: () => void;
  onPendingChange?: (pending: boolean) => void;
};

export type GiftEditorModelProps = Pick<
  GiftEditorProps,
  'item' | 'onSave' | 'onDelete' | 'onPendingChange'
> & { onSaved: () => void };
