import { useQuery } from '@tanstack/react-query';

import { roomQueries } from '../../../entities/room';
import { wishlistQuery } from '../../../entities/wishlist';
import type { RoomView } from './types';

export function useRoomViewQueries(id: string, view: RoomView, hasRoom: boolean) {
  const wishlist = useQuery({ ...wishlistQuery(id), enabled: view === 'wishlist' });
  const members = useQuery({ ...roomQueries.members(id), enabled: view === 'members' && hasRoom });
  const invitation = useQuery({
    ...roomQueries.invitation(id),
    enabled: view === 'invitation',
    staleTime: 0,
  });
  const recipient = useQuery({ ...roomQueries.recipient(id), enabled: view === 'recipient' });

  const subquery = {
    main: undefined,
    settings: undefined,
    draw: undefined,
    wishlist,
    members,
    invitation,
    recipient,
  }[view];
  return { wishlist, members, invitation, recipient, subquery };
}

export function useRoomDetailQuery(id: string) {
  return useQuery(roomQueries.detail(id));
}
