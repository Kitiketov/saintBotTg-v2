import type { ButtonHTMLAttributes } from 'react';

import type { Appearance } from '../../action-style';

export type ActionButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & Appearance;
