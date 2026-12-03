import type { RevealedAssignment, RoomDetail } from '../../../../../entities/room';

export type RecipientScreenProps = {
  room: RoomDetail;
  data: RevealedAssignment;
  telegramUsername?: string;
  onBack: () => void;
};
