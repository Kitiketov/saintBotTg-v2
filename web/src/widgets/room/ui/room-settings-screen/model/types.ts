import type { RoomDetail, UpdateRoomRequest } from '../../../../../entities/room';

export type RoomSettingsScreenProps = {
  room: RoomDetail;
  onBack: () => void;
  onSave: (request: UpdateRoomRequest) => void;
  onCancel?: () => void;
  pending?: boolean;
};
