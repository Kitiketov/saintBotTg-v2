import type { Invitation } from '../../../../../entities/room';

export type RoomInvitationScreenProps = {
  invitation: Invitation | null;
  onBack: () => void;
  onCopy: (url: string) => Promise<void>;
  onShare?: (url: string) => Promise<void>;
  onRotate?: () => void;
  onRevoke?: () => void;
};
