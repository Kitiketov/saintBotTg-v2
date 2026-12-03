import type { ScreenFlowProps } from './model/types';
import styles from './screen-flow.module.css';

export function ScreenFlow({ children, className, compact }: ScreenFlowProps) {
  return (
    <div className={className ? styles.flow + ' ' + className : styles.flow} data-compact={compact}>
      {children}
    </div>
  );
}
