export type StepNavigationProps = {
  step: 1 | 2 | 3;
  onBack: () => void;
  backDisabled?: boolean;
};
