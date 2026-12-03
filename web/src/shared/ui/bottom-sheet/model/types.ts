import type { PropsWithChildren, Ref, RefObject } from 'react';

export type BottomSheetProps = PropsWithChildren<{
  title: string;
  titleRef: Ref<HTMLHeadingElement>;
  titleClassName?: string;
  dialogRef: RefObject<HTMLDialogElement | null>;
  onClose?: () => void;
  className?: string;
  locked?: boolean;
}>;
