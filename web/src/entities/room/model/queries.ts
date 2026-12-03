import { queryOptions } from '@tanstack/react-query';

import {
  fetchInvitation,
  fetchInvitationPreview,
  fetchMembers,
  fetchRecipient,
  fetchRoom,
  fetchWishlist,
} from '../api/room';
import type { RoomScope } from './types';

export const roomKeys = {
  lists: ['rooms'] as const,
  list: (scope: RoomScope) => ['rooms', scope] as const,
  detail: (id: string) => ['room', id] as const,
  invitation: (id: string) => ['invitation', id] as const,
  preview: (code: string) => ['invitation-preview', code] as const,
  wishlist: (id: string) => ['wishlist', id] as const,
  members: (id: string) => ['members', id] as const,
  recipient: (id: string) => ['recipient', id] as const,
};

export const roomQueries = {
  detail: (id: string) =>
    queryOptions({
      queryKey: roomKeys.detail(id),
      queryFn: ({ signal }) => fetchRoom(id, signal),
    }),
  invitation: (id: string) =>
    queryOptions({
      queryKey: roomKeys.invitation(id),
      queryFn: ({ signal }) => fetchInvitation(id, signal),
      retry: false,
      staleTime: 30_000,
    }),
  preview: (code: string) =>
    queryOptions({
      queryKey: roomKeys.preview(code),
      retry: false,
      gcTime: 0,
      queryFn: ({ signal }) => fetchInvitationPreview(code, signal),
    }),
  wishlist: (id: string) =>
    queryOptions({
      queryKey: roomKeys.wishlist(id),
      queryFn: ({ signal }) => fetchWishlist(id, signal),
    }),
  members: (id: string) =>
    queryOptions({
      queryKey: roomKeys.members(id),
      queryFn: ({ signal }) => fetchMembers(id, signal),
    }),
  recipient: (id: string) =>
    queryOptions({
      queryKey: roomKeys.recipient(id),
      queryFn: ({ signal }) => fetchRecipient(id, signal),
    }),
};
