import { useCallback, useState } from 'react';
import { useInfiniteQuery, useQueries } from '@tanstack/react-query';
import { useNavigate } from 'react-router';

import { fetchRoomList, roomQueries, roomKeys } from '../../entities/room';
import type { RoomScope } from '../../entities/room';
import { apiMessage } from '../../shared/api';
import { useTelegramBack } from '../../shared/platform';
import { Status } from '../../shared/ui';
import { RoomsScreen } from './screen';

const pageSize = 30;

export function RoomsRoute() {
  const navigate = useNavigate();
  useTelegramBack(() => { void navigate('/'); });
  const [scope, setScope] = useState<RoomScope>('active');
  const [visible, setVisible] = useState<ReadonlySet<string>>(() => new Set());
  const recordVisible = useCallback((id: string) => {
    setVisible((previous) => previous.has(id) ? previous : new Set([...previous, id]));
  }, []);

  const list = useInfiniteQuery({
    queryKey: roomKeys.list(scope),
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) => fetchRoomList(scope, pageParam, pageSize, signal),
    getNextPageParam: (last, _all, offset) => last.length === pageSize ? offset + pageSize : undefined,
  });
  const rooms = [...new Map(list.data?.pages.flat().map((room) => [room.id, room])).values()];
  const hosts = rooms.filter((room) => scope === 'active' && visible.has(room.id)
    && room.status === 'registration' && room.my_membership.role === 'admin');
  const invitations = useQueries({ queries: hosts.map((room) => roomQueries.invitation(room.id)) });
  const codes = new Map(hosts.map((room, index) => [room.id, invitations[index]?.data?.code]));
  const fetchMore = () => { void list.fetchNextPage({ cancelRefetch: false }); };
  const loadMore = list.hasNextPage && !list.isFetching && !list.isFetchNextPageError ? fetchMore : undefined;
  const status = list.isError
    ? <Status message={apiMessage(list.error, 'Не удалось загрузить комнаты.')}
      retry={list.isFetchNextPageError ? fetchMore : () => { void list.refetch(); }} />
    : (list.isPending || list.isFetchingNextPage) && <Status message="Загружаем комнаты…" busy />;

  return <RoomsScreen entries={rooms.map((room) => ({ room, invitationCode: codes.get(room.id) }))}
    onTabChange={setScope} onRoomVisible={recordVisible} onLoadMore={loadMore} listStatus={status}
    onOpenRoom={(room) => { void navigate('/rooms/' + room.id); }} />;
}
