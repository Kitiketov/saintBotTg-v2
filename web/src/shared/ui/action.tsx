import type { ButtonHTMLAttributes } from 'react';
import { Link } from 'react-router';
import type { LinkProps } from 'react-router';

import copy from '../assets/controls/copy.svg';
import share from '../assets/controls/share.svg';
import shareCompact from '../assets/controls/share-compact.svg';
import styles from './action.module.css';

export type ActionVariant =
  | 'homePrimary'
  | 'homeSecondary'
  | 'primary'
  | 'share'
  | 'shareCompact'
  | 'copy'
  | 'text'
  | 'addGift'
  | 'dangerOutline';

type Appearance = { variant?: ActionVariant };

function actionClass(variant: ActionVariant, className?: string) {
  return [styles.action, styles[variant], className].filter(Boolean).join(' ');
}

function ActionIcon({ variant }: { variant: ActionVariant }) {
  if (variant === 'addGift') return <span aria-hidden="true" className={styles.plus}>+</span>;
  if (variant === 'copy') return <img alt="" src={copy} />;
  if (variant === 'share') return <img alt="" src={share} />;
  if (variant === 'shareCompact') return <img alt="" src={shareCompact} />;
  return null;
}

export function ActionButton({
  variant = 'primary', className, children, type = 'button', ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & Appearance) {
  return (
    <button {...props} type={type} className={actionClass(variant, className)}>
      <ActionIcon variant={variant} />
      <span>{children}</span>
    </button>
  );
}

export function ActionLink({
  variant = 'primary', className, children, ...props
}: LinkProps & Appearance) {
  return (
    <Link {...props} className={actionClass(variant, className)}>
      <ActionIcon variant={variant} />
      <span>{children}</span>
    </Link>
  );
}

type NextButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children' | 'type'> & {
  pendingLabel?: string;
};

export function NextButton({ pendingLabel, disabled, ...props }: NextButtonProps) {
  return (
    <ActionButton type="submit" disabled={disabled || pendingLabel !== undefined} {...props}>
      {pendingLabel ?? 'Далее\u00a0 →'}
    </ActionButton>
  );
}
