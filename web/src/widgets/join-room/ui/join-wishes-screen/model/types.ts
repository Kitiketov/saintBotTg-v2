import type { WishlistPatch } from '../../../../../entities/wishlist';
import type { StepProps } from '../../../model/types';

export type JoinWishesProps = StepProps & {
  roomName: string;
  comment: string;
  onCommentChange: (comment: string) => void;
  onSave: (wishlist: WishlistPatch) => void;
  onAddGift: () => void;
  onSkip: () => void;
};
