import type { RoomDetail } from '../../../entities/room';

export type RoomView = 'main' | 'wishlist' | 'members' | 'settings' | 'invitation' | 'draw' | 'recipient';
export type RoomAction = 'participation' | 'start' | 'complete' | 'cancel' | 'rotate' | 'revoke' | 'leave' | 'transfer';
export type RoomNavigationOptions = { room?: RoomDetail; reset: () => void };
