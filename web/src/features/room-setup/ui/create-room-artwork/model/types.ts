export type Layer = readonly [
  src: string,
  left: number,
  top: number,
  width: number,
  height?: number,
];

export type Scene = { width: number; height: number; layers: readonly Layer[] };

export type CreateRoomArtworkProps = { step: 1 | 2 | 3 };
