import type { InputHTMLAttributes, TextareaHTMLAttributes } from 'react';

import styles from './field.module.css';

type FieldProps = InputHTMLAttributes<HTMLInputElement> & {
  variant?: 'text' | 'amount' | 'date';
};

export function Field({ variant = 'text', className, type, ...props }: FieldProps) {
  return (
    <input
      {...props}
      type={type ?? (variant === 'date' ? 'date' : 'text')}
      className={[styles.field, styles[variant], className].filter(Boolean).join(' ')}
    />
  );
}

export function TextArea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={[styles.field, styles.multiline, className].filter(Boolean).join(' ')} />;
}
