import type { ReactNode } from 'react';

export type StepScreenProps = { step: 1 | 2 | 3; onBack: () => void; children: ReactNode };
