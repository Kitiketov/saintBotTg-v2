import { Link } from 'react-router';

import { ActionIcon } from '../action-icon';
import { actionClass } from '../action-style';
import type { ActionLinkProps } from './model/types';

export function ActionLink({
  variant = 'primary',
  className,
  children,
  ...props
}: ActionLinkProps) {
  return (
    <Link {...props} className={actionClass(variant, className)}>
      <ActionIcon variant={variant} />
      <span>{children}</span>
    </Link>
  );
}
