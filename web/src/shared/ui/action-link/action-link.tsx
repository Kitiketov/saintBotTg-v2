import { Link } from 'react-router';
import type { ActionLinkProps } from './model/types';







import { actionClass } from '../action-style';

import { ActionIcon } from '../action-icon';



export function ActionLink({
  variant = 'primary', className, children, ...props
}: ActionLinkProps) {
  return (
    <Link {...props} className={actionClass(variant, className)}>
      <ActionIcon variant={variant} />
      <span>{children}</span>
    </Link>
  );
}
