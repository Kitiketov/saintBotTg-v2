import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import '../src/shared/styles/fonts.css';
import '../src/shared/styles/tokens.css';
import type { ActionVariant } from '../src/shared/ui';
import {
  ActionButton,
  CodeInput,
  CountdownBanner,
  CountdownDigit,
  Field,
  NextButton,
  Switch,
  TextArea,
} from '../src/shared/ui';
import { IconGallery } from './icon-gallery';
import { demoInvitationCodeLength, demoJoinCode } from './room-data';
import './ui.css';

const actions: Record<ActionVariant, string> = {
  homePrimary: 'СОЗДАТЬ КОМНАТУ',
  homeSecondary: 'ПРИСОЕДИНИТЬСЯ',
  primary: 'Далее',
  share: 'Поделиться приглашением',
  shareCompact: 'Поделиться приглашением',
  copy: 'Скопировать код',
  text: 'Пропустить',
  addGift: 'Добавить подарок',
  dangerOutline: 'Удалить участника',
};

function Catalog() {
  const [participates, setParticipates] = useState(false);
  const [includedInDraw, setIncludedInDraw] = useState(true);
  const [roomCode, setRoomCode] = useState(demoJoinCode);
  const [press, setPress] = useState<{ label: string; count: number }>();

  useEffect(() => {
    const sectionId = window.location.hash.slice(1);
    document.getElementById(sectionId)?.scrollIntoView();
  }, []);

  function previewPress(label: string) {
    setPress((last) => ({ label, count: last?.label === label ? last.count + 1 : 1 }));
  }
  return (
    <>
      <h1>Компоненты Kotanta</h1>
      <section id="countdown" aria-labelledby="countdown-title">
        <h2 id="countdown-title">До Нового года</h2>
        <div className="countdown-example">
          <CountdownBanner days={100} />
        </div>
        <ul className="digit-examples" aria-label="Авторские цифры">
          {Array.from({ length: 10 }, (_, digit) => (
            <li key={digit}>
              <figure>
                <CountdownDigit digit={digit} />
                <figcaption>{digit}</figcaption>
              </figure>
            </li>
          ))}
        </ul>
      </section>
      <section>
        <h2 id="buttons">Кнопки</h2>
        <p className="button-guide">
          Приглушённые кнопки недоступны. Наведи мышь на обычную кнопку, затем нажми её, чтобы
          увидеть подтверждение.
        </p>
        {(Object.entries(actions) as [ActionVariant, string][]).map(([variant, label]) => (
          <div className="examples" key={variant}>
            <ActionButton variant={variant} onClick={() => previewPress(label)}>
              {label}
            </ActionButton>
            <ActionButton variant={variant} disabled>
              {label}
            </ActionButton>
          </div>
        ))}
        <div className="examples">
          <NextButton onClick={() => previewPress('Далее →')} />
          <NextButton disabled />
        </div>
        <p className="button-preview-status" role="status">
          {press && (
            <>
              «{press.label}» · нажатий: {press.count}
            </>
          )}
        </p>
      </section>
      <section id="switch" aria-labelledby="switch-title">
        <h2 id="switch-title">Переключатель</h2>
        <div className="examples switch-examples">
          <Switch
            label="Я тоже участвую"
            description="Можно быть только организатором."
            checked={participates}
            onChange={setParticipates}
          />
          <Switch
            label="Участвую в жеребьёвке"
            checked={includedInDraw}
            onChange={setIncludedInDraw}
          />
        </div>
      </section>
      <section>
        <h2>Поля</h2>
        <label>
          Текст <Field defaultValue="Друзья_2027" />
        </label>
        <label>
          Сумма <Field variant="amount" inputMode="decimal" placeholder="от 500 ₽" />
        </label>
        <label>
          Дата <Field variant="date" defaultValue="2027-12-31" />
        </label>
        <label>
          Комментарий <TextArea placeholder="Напиши пожелание…" />
        </label>
        <label>
          Недоступное поле <Field defaultValue="Друзья_2027" disabled />
        </label>
        <div className="code-example">
          <label htmlFor="example-room-code">Код комнаты</label>
          <CodeInput
            id="example-room-code"
            length={demoInvitationCodeLength}
            value={roomCode}
            onValueChange={setRoomCode}
          />
        </div>
      </section>
      <IconGallery />
      <section>
        <h2>Авторская кириллица</h2>
        <p className="display">АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ</p>
      </section>
      <section aria-labelledby="scenarios-title">
        <h2 id="scenarios-title">Компоненты в сценариях</h2>
        <a href="./create-room.html">Создание комнаты</a>
        <a href="./join.html">Вступление в комнату</a>
        <a href="./rooms.html">Мои комнаты</a>
        <a href="./room.html">Комната участника</a>
        <a href="./room.html?rules">Правила игры</a>
        <a href="./room.html?organizer">Комната организатора</a>
        <a href="./room.html?settings">Настройки комнаты</a>
        <a href="./room.html?invite">Приглашение в комнату</a>
        <a href="./room.html?drawn">Игра началась</a>
        <a href="./room.html?members">Участники комнаты</a>
        <a href="./room.html?gift">Редактор подарка</a>
      </section>
    </>
  );
}

const root = document.getElementById('catalog');
if (root) {
  createRoot(root).render(<Catalog />);
}
