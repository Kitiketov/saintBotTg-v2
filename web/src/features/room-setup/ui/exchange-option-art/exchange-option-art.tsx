import tree from '../../../../shared/assets/create-room/choice-tree.svg';
import type { ExchangeOptionArtProps } from './model/types';

import giftBox from '../../../../shared/assets/create-room/choice-gift-box.svg';

import giftBow from '../../../../shared/assets/create-room/choice-gift-bow.svg';

import letter from '../../../../shared/assets/create-room/choice-letter.svg';





import styles from './exchange-option-art.module.css';




export function ExchangeOptionArt({ value }: ExchangeOptionArtProps) {
  return (
    <span className={styles.choiceArt} aria-hidden="true">
      {value === 'together' ? (
        <><img src={tree} alt="" /><img src={giftBox} alt="" /><img src={giftBow} alt="" /></>
      ) : <img className={styles.letter} src={letter} alt="" />}
    </span>
  );
}
