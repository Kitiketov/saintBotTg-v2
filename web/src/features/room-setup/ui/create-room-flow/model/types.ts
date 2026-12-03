import type { CreateRoomRequest,Invitation } from '../../../../../entities/room';
import type { CreateRoomDraft } from '../../../model/types';

export type CreateRoomFlowProps = {
  initialDraft: CreateRoomDraft;
  initialStep?: 1 | 2;
  initialInvitation?: Invitation;
  createRoom: (request: CreateRoomRequest) => Promise<Invitation | null>;
  onExit: () => void;
  onShare?: (url: string) => Promise<void>;
  onCopy: (url: string) => Promise<void>;
};
