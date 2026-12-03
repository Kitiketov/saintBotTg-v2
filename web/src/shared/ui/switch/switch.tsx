import { useId } from 'react';
import type { SwitchProps } from './model/types';

import switchOff from '../../assets/controls/switch-off.svg';

import styles from './switch.module.css';





export function Switch({ label, description, checked, disabled, onChange }: SwitchProps) {
  const id = useId();
  return (
    <label className={styles.label}>
      <span className={styles.text}>
        <strong id={id}>{label}</strong>
        {description && <small id={id + '-description'}>{description}</small>}
      </span>
      <span className={styles.track} data-checked={checked}>
        <input
          type="checkbox"
          role="switch"
          aria-labelledby={id}
          aria-describedby={description ? id + '-description' : undefined}
          checked={checked}
          disabled={disabled}
          onChange={(event) => onChange(event.target.checked)}
        />
        <img src={switchOff} alt="" />
      </span>
    </label>
  );
}
