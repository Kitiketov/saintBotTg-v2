import type { RoomDetail } from '../../../../../entities/room';

export type WaitingRoomScreenProps = {
  room: RoomDetail;
  onBack: () => void;
  onWishes: () => void;
  onMembers: () => void;
  onLeave?: () => void;
  initiallyShowingRules?: boolean;
};
