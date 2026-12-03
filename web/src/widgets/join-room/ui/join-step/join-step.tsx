import type { StepScreenProps } from './model/types';







import { ArtScreen,StepNavigation } from '../../../../shared/ui';


import styles from './join-step.module.css';






export function StepScreen({ step, onBack, children }: StepScreenProps) {
  return (
    <ArtScreen hasUpperThread>
      <div className={styles.flow}>
        <StepNavigation step={step} onBack={onBack} />
        {children}
      </div>
    </ArtScreen>
  );
}
