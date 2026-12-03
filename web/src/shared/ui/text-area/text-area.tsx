import { fieldStyles } from '../field-style';
import type { TextAreaProps } from './model/types';
import styles from './text-area.module.css';

export function TextArea({ className, ...props }: TextAreaProps) {
  return (
    <textarea
      {...props}
      className={[fieldStyles.field, styles.multiline, className].filter(Boolean).join(' ')}
    />
  );
}
