import type { FieldProps } from './model/types';

import stylesPart1 from '../field-style/field-base.module.css';
import styles from './field.module.css';





export function Field({ variant = 'text', className, type, ...props }: FieldProps) {
  return (
    <input
      {...props}
      type={type ?? (variant === 'date' ? 'date' : 'text')}
      className={[stylesPart1.field, styles[variant], className].filter(Boolean).join(' ')}
    />
  );
}
