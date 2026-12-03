import { ActionIcon } from '../action-icon';
import { actionClass } from '../action-style';
import type { ActionButtonProps } from './model/types';

export function ActionButton({
  variant = 'primary',
  className,
  children,
  type = 'button',
  ...props
}: ActionButtonProps) {
  return (
    <button {...props} type={type} className={actionClass(variant, className)}>
      <ActionIcon variant={variant} />
      <span>{children}</span>
    </button>
  );
}
