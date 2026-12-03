import type { StepProps } from '../../../model/types';

export type JoinCodeProps = StepProps & {
  code: string;
  codeLength: number;
  onCodeChange: (code: string) => void;
  onSubmit: (code: string) => void;
};
