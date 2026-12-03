import type { ActionButtonProps } from './model/types';








import { actionClass } from '../action-style';

import { ActionIcon } from '../action-icon';



export function ActionButton({
  variant = 'primary', className, children, type = 'button', ...props
}: ActionButtonProps) {
  return (
    <button {...props} type={type} className={actionClass(variant, className)}>
      <ActionIcon variant={variant} />
      <span>{children}</span>
    </button>
  );
}
