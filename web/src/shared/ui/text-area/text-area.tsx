import type { TextAreaProps } from './model/types';

import styles from '../field-style/field-base.module.css';
import stylesPart1 from './text-area.module.css';



export function TextArea({ className, ...props }: TextAreaProps) {
  return <textarea {...props} className={[styles.field, stylesPart1.multiline, className].filter(Boolean).join(' ')} />;
}
