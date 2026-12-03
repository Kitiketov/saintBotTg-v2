import type { RoomProgressProps } from './model/types';

export function RoomProgress({ value, total, registering }: RoomProgressProps) {
  if (total === 0) {
    return null;
  }

  return (
    <>
      <p>
        {value} из {total} {registering ? 'заполнили пожелания' : 'подготовили подарки'}
      </p>
      <progress
        aria-label={registering ? 'Пожелания заполнены' : 'Подарки готовы'}
        value={value}
        max={total}
      />
    </>
  );
}
