export type Slot = [src: string, x: number, y: number, width: number, height?: number];

export type Scene = { width: number; height: number; art: Slot[] };

export type RoomArtProps = {
  scene: 'host' | 'observer' | 'sealed' | 'draw' | 'recipient' | 'settings' | 'invite';
};
