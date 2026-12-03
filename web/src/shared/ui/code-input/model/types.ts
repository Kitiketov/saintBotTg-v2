import type { ComponentPropsWithoutRef } from 'react';

export type CodeInputProps = Omit<
  ComponentPropsWithoutRef<'input'>,
  'onChange' | 'type' | 'value'
> & {
  length: number;
  value: string;
  onValueChange: (value: string) => void;
};
