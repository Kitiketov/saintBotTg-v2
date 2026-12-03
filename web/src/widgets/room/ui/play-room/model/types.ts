import type { RoomDetail } from '../../../../../entities/room';

export type PlayRoomScreenProps = {
  room: RoomDetail;
  onBack: () => void;
  onInvite?: () => void;
  onSettings?: () => void;
  onParticipationChange?: (participates: boolean) => void;
  pending?: boolean;
  onStart: () => void;
  onWishes: () => void;
  onMembers: () => void;
  onLeave?: () => void;
  onReveal: () => void;
  onReady: (ready: boolean) => void;
  onReminder: () => void;
  onComplete: () => void;
};
