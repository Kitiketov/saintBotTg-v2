import type { CreateRoomRequest } from '../../../entities/room';
import type { RoomSettings } from '../../../entities/room';

export type CreateRoomDraft = Pick<CreateRoomRequest, 'name' | 'participates'> & { rules: RulesDraft };

export type RulesDraft = {
  min: string;
  max: string;
  date: string;
  exchangeType: RoomSettings['exchange_type'];
};
