import type { RoomSummary } from './types';



export const statuses: Record<RoomSummary['status'], string> = {
  registration: 'Ждём жеребьёвку',
  active: 'Игра началась',
  completed: 'Игра завершена',
  cancelled: 'Игра отменена',
};
