import type { CreateRoomFlowOptions } from '../../../model/types';

export type CreateRoomFlowProps = CreateRoomFlowOptions & {
  onShare?: (url: string) => Promise<void>;
  onCopy: (url: string) => Promise<void>;
};
