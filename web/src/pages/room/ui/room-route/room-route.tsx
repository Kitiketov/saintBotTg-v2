import { useParams } from 'react-router';








import { Status } from '../../../../shared/ui';











import { RoomController } from '../room-controller/room-controller';



export function RoomRoute() {
  const { id } = useParams();
  if (!id) return <Status message="Комната не найдена." />;
  return <RoomController key={id} id={id} />;
}
