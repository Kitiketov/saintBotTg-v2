import type { PropsWithChildren } from 'react';

export type ArtScreenProps = PropsWithChildren<{
  hasUpperThread?: boolean;
  upperThreadArt?: { src: string; width: number; leftPercent: number };
}>;
