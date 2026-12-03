import { exchangeTypeLabels } from '../src/entities/room';
import { ExchangeOptionArt } from '../src/features/room-setup';
import back from '../src/shared/assets/controls/back.svg';
import calendar from '../src/shared/assets/controls/calendar.svg';
import coins from '../src/shared/assets/controls/coins.svg';
import copy from '../src/shared/assets/controls/copy.svg';
import date from '../src/shared/assets/controls/date.svg';
import shareCompact from '../src/shared/assets/controls/share-compact.svg';
import share from '../src/shared/assets/controls/share.svg';
import choiceSelected from '../src/shared/assets/create-room/choice-selected.svg';
import choiceUnselected from '../src/shared/assets/create-room/choice-unselected.svg';
import coinsSmall from '../src/shared/assets/create-room/coins-icon.svg';
import dateSmall from '../src/shared/assets/create-room/date-icon.svg';
import giftMedium from '../src/shared/assets/create-room/gift-icon.svg';
import peopleMedium from '../src/shared/assets/create-room/people-icon.svg';
import forward from '../src/shared/assets/room/forward.svg';
import giftSmall from '../src/shared/assets/room/gift-24.svg';
import gift from '../src/shared/assets/room/gift-32.svg';
import help from '../src/shared/assets/room/help.svg';
import memberActions from '../src/shared/assets/room/member-actions.svg';
import people from '../src/shared/assets/room/people-24.svg';
import rowArrow from '../src/shared/assets/rooms/row-arrow.svg';

const icons: {
  label: string;
  samples: { src: string; tone?: 'pine' | 'red'; width?: number }[];
}[] = [
  { label: 'Назад', samples: [{ src: back, tone: 'pine' }] },
  { label: 'Открыть', samples: [{ src: forward, width: 20 }, { src: rowArrow }] },
  { label: 'Календарь', samples: [{ src: calendar }, { src: dateSmall }, { src: date }] },
  { label: 'Монеты', samples: [{ src: coinsSmall }, { src: coins }] },
  { label: 'Подарок', samples: [{ src: giftSmall }, { src: giftMedium }, { src: gift }] },
  { label: 'Участники', samples: [{ src: people }, { src: peopleMedium }] },
  { label: 'Действия участника', samples: [{ src: memberActions }] },
  {
    label: 'Поделиться',
    samples: [
      { src: shareCompact, tone: 'red' },
      { src: share, tone: 'red' },
    ],
  },
  { label: 'Копировать', samples: [{ src: copy }] },
  { label: 'Правила игры', samples: [{ src: help, tone: 'pine' }] },
  { label: 'Вариант вручения', samples: [{ src: choiceUnselected }, { src: choiceSelected }] },
];

export function IconGallery() {
  return (
    <section id="icons" aria-labelledby="icons-title">
      <h2 id="icons-title">Иконки</h2>
      <ul className="icon-examples">
        {icons.map(({ label, samples }) => (
          <li key={label}>
            <figure>
              <div className="icon-samples">
                {samples.map(({ src, tone, width }) => (
                  <span className="icon-sample" data-tone={tone} key={src}>
                    <img alt="" src={src} width={width} />
                  </span>
                ))}
              </div>
              <figcaption>{label}</figcaption>
            </figure>
          </li>
        ))}
        <li>
          <figure>
            <div className="icon-samples">
              <span className="icon-sample">
                <ExchangeOptionArt value="together" />
              </span>
            </div>
            <figcaption>{exchangeTypeLabels.together}</figcaption>
          </figure>
        </li>
        <li>
          <figure>
            <div className="icon-samples">
              <span className="icon-sample">
                <ExchangeOptionArt value="secret" />
              </span>
            </div>
            <figcaption>{exchangeTypeLabels.secret}</figcaption>
          </figure>
        </li>
      </ul>
    </section>
  );
}
