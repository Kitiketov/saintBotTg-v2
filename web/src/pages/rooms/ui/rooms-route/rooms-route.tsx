import { useNavigate } from 'react-router';

import { apiMessage } from '../../../../shared/api';
import { useTelegramBack } from '../../../../shared/platform';
import { Status } from '../../../../shared/ui';
import { RoomsScreen, useRoomList } from '../../../../widgets/room-list';

export function RoomsRoute() {
  const navigate = useNavigate();
  useTelegramBack(() => {
    void navigate('/');
  });
  const { entries, setScope, recordVisible, loadMore, list, fetchMore } = useRoomList();
  const status = list.isError ? (
    <Status
      message={apiMessage(list.error, 'Не удалось загрузить комнаты.')}
      retry={
        list.isFetchNextPageError
          ? fetchMore
          : () => {
              void list.refetch();
            }
      }
    />
  ) : (
    (list.isPending || list.isFetchingNextPage) && <Status message="Загружаем комнаты…" busy />
  );

  return (
    <RoomsScreen
      entries={entries}
      onTabChange={setScope}
      onRoomVisible={recordVisible}
      onLoadMore={loadMore}
      listStatus={status}
      onOpenRoom={(room) => {
        void navigate('/rooms/' + room.id);
      }}
    />
  );
}
