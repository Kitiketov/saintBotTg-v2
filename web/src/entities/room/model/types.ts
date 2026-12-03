import type { components, paths } from '../../../shared/api';

type Schema = components['schemas'];
export type RoomDetail = Schema['RoomDetail'];
export type RoomScope = NonNullable<
  NonNullable<paths['/api/v1/rooms']['get']['parameters']['query']>['scope']
>;
export type RoomSummary = Schema['RoomSummary'];
export type RoomStatus = Schema['RoomStatus'];
export type RoomSettings = Schema['RoomSettings'];
export type Membership = Schema['Membership'];
export type Invitation = Schema['Invitation'];
export type InvitationPreview = Schema['InvitationPreview'];
export type RevealedAssignment = Schema['RevealedAssignment'];
export type CreateRoomRequest = Schema['CreateRoomRequest'];
export type UpdateRoomRequest = Schema['UpdateRoomRequest'];
export type Wishlist = Schema['Wishlist'];
export type WishlistItem = Schema['WishlistItem'];
export type Media = Schema['Media'];
export type WishlistPatch = Schema['WishlistPatch'];
export type WishlistItemRequest = Schema['WishlistItemRequest'];
export type WishlistItemPatch = Schema['WishlistItemPatch'];
