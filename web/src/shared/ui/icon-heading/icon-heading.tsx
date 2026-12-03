import type { IconHeadingProps } from './model/types';
import styles from './icon-heading.module.css';

export function IconHeading({ icon, title, caption, id }: IconHeadingProps) {
  return (
    <div className={styles.ruleHeading}>
      <img src={icon} alt="" />
      <div>
        <h2 id={id}>{title}</h2>
        <p>{caption}</p>
      </div>
    </div>
  );
}
