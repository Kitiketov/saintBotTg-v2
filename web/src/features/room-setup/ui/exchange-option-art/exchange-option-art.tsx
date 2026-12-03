import giftBow from '../../../../shared/assets/create-room/choice-gift-bow.svg';
import giftBox from '../../../../shared/assets/create-room/choice-gift-box.svg';
import letter from '../../../../shared/assets/create-room/choice-letter.svg';
import tree from '../../../../shared/assets/create-room/choice-tree.svg';
import styles from './exchange-option-art.module.css';
import type { ExchangeOptionArtProps } from './model/types';

export function ExchangeOptionArt({ value }: ExchangeOptionArtProps) {
  return (
    <span className={styles.choiceArt} aria-hidden="true">
      {value === 'together' ? (
        <>
          <img src={tree} alt="" />
          <img src={giftBox} alt="" />
          <img src={giftBow} alt="" />
        </>
      ) : (
        <img className={styles.letter} src={letter} alt="" />
      )}
    </span>
  );
}
