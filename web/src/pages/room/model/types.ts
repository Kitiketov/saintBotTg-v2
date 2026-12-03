import type { NavigateFunction } from 'react-router';
import type { useRoomTask } from './use-room-task';

import type { RoomDetail } from '../../../entities/room';

export type RoomView =
  | 'main'
  | 'wishlist'
  | 'members'
  | 'settings'
  | 'invitation'
  | 'draw'
  | 'recipient';
export type RoomAction =
  | 'participation'
  | 'start'
  | 'complete'
  | 'cancel'
  | 'rotate'
  | 'revoke'
  | 'leave'
  | 'transfer';
export type RoomNavigationOptions = { room?: RoomDetail; reset: () => void };

export type RoomCommandOptions = {
  id: string;
  revealed?: boolean;
  show: (view: RoomView) => void;
  navigate: NavigateFunction;
  task: ReturnType<typeof useRoomTask>;
};
