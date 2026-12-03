import type { CreateRoomRequest, Invitation, RoomSettings } from '../../../entities/room';

export type CreateRoomDraft = Pick<CreateRoomRequest, 'name' | 'participates'> & {
  rules: RulesDraft;
};

export type RulesDraft = {
  min: string;
  max: string;
  date: string;
  exchangeType: RoomSettings['exchange_type'];
};

export type CreateRoomFlowOptions = {
  initialDraft: CreateRoomDraft;
  initialStep?: 1 | 2;
  initialInvitation?: Invitation;
  createRoom: (request: CreateRoomRequest) => Promise<Invitation | null>;
  onExit: () => void;
};
