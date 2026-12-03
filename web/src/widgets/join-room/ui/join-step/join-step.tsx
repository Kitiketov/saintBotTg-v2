import { ArtScreen, ScreenFlow, StepNavigation } from '../../../../shared/ui';
import type { StepScreenProps } from './model/types';

export function StepScreen({ step, onBack, children }: StepScreenProps) {
  return (
    <ArtScreen hasUpperThread>
      <ScreenFlow>
        <StepNavigation step={step} onBack={onBack} />
        {children}
      </ScreenFlow>
    </ArtScreen>
  );
}
