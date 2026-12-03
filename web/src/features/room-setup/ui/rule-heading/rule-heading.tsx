import type { RuleHeadingProps } from './model/types';
import styles from './rule-heading.module.css';



export function RuleHeading({ icon, title, caption, id }: RuleHeadingProps) {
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
