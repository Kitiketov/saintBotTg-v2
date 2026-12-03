import styles from '../action.module.css';

import type { ActionVariant } from '../model/types';



export function actionClass(variant: ActionVariant, className?: string) {
  return [styles.action, styles[variant], className].filter(Boolean).join(' ');
}
