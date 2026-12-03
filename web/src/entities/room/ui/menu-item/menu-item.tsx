import forward from '../../../../shared/assets/room/forward.svg';
import type { MenuItemProps } from './model/types';









import styles from './menu-item.module.css';



export function MenuItem({ label, icon, onClick }: MenuItemProps) {
  return (
    <button className={styles.menuItem} type="button" onClick={onClick}>
      <img src={icon} alt="" />
      <span>{label}</span>
      <img src={forward} alt="" />
    </button>
  );
}
