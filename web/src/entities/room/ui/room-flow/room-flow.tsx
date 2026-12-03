import type { RoomFlowProps } from './model/types';
import styles from './room-flow.module.css';

export function RoomFlow({ children, className, compact }: RoomFlowProps) {
  return (
    <div className={className ? styles.flow + ' ' + className : styles.flow} data-compact={compact}>
      {children}
    </div>
  );
}
