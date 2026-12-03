import copy from '../../assets/controls/copy.svg';
import shareCompact from '../../assets/controls/share-compact.svg';
import share from '../../assets/controls/share.svg';
import styles from './action-icon.module.css';
import type { ActionIconProps } from './model/types';

export function ActionIcon({ variant }: ActionIconProps) {
  if (variant === 'addGift') {
    return (
      <span aria-hidden="true" className={styles.plus}>
        +
      </span>
    );
  }
  if (variant === 'copy') {
    return <img alt="" src={copy} />;
  }
  if (variant === 'share') {
    return <img alt="" src={share} />;
  }
  if (variant === 'shareCompact') {
    return <img alt="" src={shareCompact} />;
  }
  return null;
}
