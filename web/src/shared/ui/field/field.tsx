import { fieldStyles } from '../field-style';
import styles from './field.module.css';
import type { FieldProps } from './model/types';

export function Field({ variant = 'text', className, type, ...props }: FieldProps) {
  return (
    <input
      {...props}
      type={type ?? (variant === 'date' ? 'date' : 'text')}
      className={[fieldStyles.field, styles[variant], className].filter(Boolean).join(' ')}
    />
  );
}
