import { MotionStar } from '../../shared/ui';
import berries from '../../shared/assets/join/wishes-berries.svg';
import gift from '../../shared/assets/join/wishes-gift.png';
import sprig from '../../shared/assets/join/wishes-sprig.svg';
import star from '../../shared/assets/join/wishes-star.svg';
import goldStar from '../../shared/assets/join/wishes-star-gold.svg';
import styles from './join.module.css';

export function WishesArtwork() {
  return (
    <div className={styles.wishesArt} aria-hidden="true">
      <img className={styles.sprig} src={sprig} alt="" />
      <img className={styles.berries} src={berries} alt="" />
      <img className={styles.gift} src={gift} alt="" />
      <MotionStar className={styles.wishesStar} src={star} />
      <MotionStar className={styles.wishesGoldStar} src={goldStar} tone="gold" />
    </div>
  );
}
